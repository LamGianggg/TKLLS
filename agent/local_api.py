"""Supervise one loopback llama.cpp service (or remote Lab GPU API) for planning, generation and repairs.

Supports both 14B/12B GGUF models (e.g. Qwen2.5-Coder-14B-Instruct IQ4_XS / Q4_K_M on D:\\verilogDB\\models)
and legacy 7B GGUF fallback, with automatic size-matched LoRA selection and 4 GB VRAM safety (KV q8_0 + safe ngl).
"""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import time
from urllib.error import HTTPError
from urllib.request import build_opener, ProxyHandler, Request

from model_flow import ROOT, OutputLimitError

MODEL_CANDIDATES = (
    "Qwen2.5-Coder-14B-Instruct-IQ4_XS.gguf",
    "qwen2.5-coder-14b-instruct-q4_k_m.gguf",
    "Qwen2.5-Coder-14B-Instruct-Q4_K_M.gguf",
    "qwen2.5-coder-14b-instruct-iq4_xs.gguf",
    "qwen2.5-coder-7b-instruct-q4_k_m.gguf",
)

ADAPTERS_14B = (
    "rtl14b-kb5-grpo-lora.gguf",
    "rtl14b-kb4-orpo-lora.gguf",
    "rtl14b-kb2-curriculum-lora.gguf",
    "rtl14b-kb1-lora.gguf",
)

ADAPTERS_7B = (
    "rtl-output-lora.gguf",
)


def parallel_width(models_url: str, headers: dict | None = None) -> int:
    """Candidates raced per repair round: 3 on vLLM, which batches requests, else 1.

    serve_lab_api.py and llama-server answer one request at a time, so racing there would only add waiting.
    TKLLS_PARALLEL (1-6) overrides the detection.
    """
    forced = (os.getenv("TKLLS_PARALLEL") or "").strip()
    if forced.isdigit():
        return max(1, min(6, int(forced)))
    try:
        with build_opener(ProxyHandler({})).open(Request(models_url, headers=headers or {}), timeout=2) as reply:
            models = json.load(reply).get("data") or []
    except (OSError, ValueError, AttributeError):
        return 1
    return 3 if any(m.get("owned_by") == "vllm" for m in models) else 1


def is_large_model(checkpoint) -> bool:
    if not checkpoint:
        return False
    p = Path(checkpoint)
    low = p.name.lower()
    if "14b" in low or "12b" in low:
        return True
    try:
        return p.is_file() and p.stat().st_size >= 6_500_000_000
    except OSError:
        return False


def checkpoint_path():
    env_path = os.getenv("MODEL_GGUF") or os.getenv("QWEN_GGUF")
    if env_path:
        return Path(env_path)
    search_dirs = [
        ROOT.parent / "models",
        ROOT / "models",
        Path(os.getenv("LOCALAPPDATA", ".")) / "TKLLS/models",
        Path.home() / "AppData/Local/TKLLS/models",
    ]
    for name in MODEL_CANDIDATES:
        for folder in search_dirs:
            path = folder / name
            if path.is_file():
                return path
    return None


def default_adapter_for(checkpoint):
    """Auto-select a LoRA adapter whose architecture/size matches the chosen base GGUF."""
    art_dir = ROOT / "training/artifacts"
    candidates = ADAPTERS_14B if is_large_model(checkpoint) else ADAPTERS_7B
    for name in candidates:
        p = art_dir / name
        if p.is_file():
            return p
    return None


def _resolve_adapter(checkpoint, adapter):
    explicit = adapter or os.getenv("TKLLS_RTL_LORA")
    if explicit:
        p = Path(explicit)
        if not p.is_file():
            raise ValueError(f"Không tìm thấy adapter: {p}")
        large = is_large_model(checkpoint)
        low = p.name.lower()
        if large and low == "rtl-output-lora.gguf":
            print("[WARN] Bỏ qua rtl-output-lora.gguf (7B) vì base model là 14B.", flush=True)
            return default_adapter_for(checkpoint)
        if (not large) and ("14b" in low or "12b" in low):
            print(f"[WARN] Bỏ qua {p.name} (14B) vì base model là 7B.", flush=True)
            return default_adapter_for(checkpoint)
        return p
    return default_adapter_for(checkpoint)


@contextmanager
def serve(checkpoint, layers, folder, adapter=None):
    remote_url = (os.getenv("TKLLS_REMOTE_URL") or "").strip().rstrip("/")
    client = build_opener(ProxyHandler({}))

    if remote_url:
        base_model = os.getenv("TKLLS_REMOTE_BASE_MODEL") or os.getenv("TKLLS_REMOTE_MODEL", "Qwen/Qwen2.5-Coder-14B-Instruct")
        rtl_model = os.getenv("TKLLS_REMOTE_RTL_MODEL") or os.getenv("TKLLS_REMOTE_MODEL", "rtl")
        repair_model = os.getenv("TKLLS_REMOTE_REPAIR_MODEL") or os.getenv("TKLLS_REMOTE_MODEL", "repair")
        print(
            f"[API] Kết nối server GPU Lab: {remote_url} (base={base_model}, rtl={rtl_model}, repair={repair_model})",
            flush=True,
        )

        def generate_remote(prompt, instructions, json_output=False, adapter_scale=1.0, temperature=0.0):
            low_p = prompt.lower()
            is_repair = (
                ("SPEC2RTL_FAIL" in prompt)
                or ("Repair this RTL:" in prompt)
                or ("Previous attempt failed with:" in prompt)
                or ("sửa lỗi" in low_p)
                or ("lỗi mô phỏng" in low_p)
            )
            if json_output or adapter_scale <= 0.0:
                chosen_model = base_model
            elif is_repair:
                chosen_model = repair_model
            else:
                chosen_model = rtl_model
            payload = {
                "model": chosen_model,
                "messages": [{"role": "system", "content": instructions}, {"role": "user", "content": prompt}],
                "temperature": float(temperature),
                "max_tokens": 1400 if json_output else 3072,
            }
            if temperature > 0:
                payload["repeat_penalty"] = 1.08
            if json_output:
                payload["response_format"] = {"type": "json_object"}
            if chosen_model == os.getenv("TKLLS_REMOTE_MODEL", "tklls-qwen"):
                payload["lora"] = [{"id": 0, "scale": 0.0 if json_output else adapter_scale}]
            req = Request(remote_url + "/v1/chat/completions", json.dumps(payload).encode(),
                          {"Content-Type": "application/json"})
            try:
                with client.open(req, timeout=420) as reply:
                    data = json.load(reply)
            except HTTPError as e:
                raise ValueError(f"Remote HTTP {e.code}: {e.read(800).decode(errors='replace')}") from e
            choice = data["choices"][0]
            if choice.get("finish_reason") == "length":
                raise OutputLimitError("Model đã đạt giới hạn token. Hãy chia nhỏ đặc tả.")
            return choice["message"]["content"], data.get("usage", {})

        generate_remote.parallel = parallel_width(remote_url + "/v1/models")
        yield generate_remote
        return

    exe = server_path()
    if not Path(exe).is_file() or not checkpoint or not Path(checkpoint).is_file():
        raise ValueError("Cần llama-server (LLAMA_SERVER) và checkpoint GGUF (QWEN_GGUF hoặc D:\\verilogDB\\models\\).")

    checkpoint = Path(checkpoint)
    large = is_large_model(checkpoint)
    env_ngl = os.getenv("TKLLS_GPU_LAYERS")
    if env_ngl is not None and env_ngl.strip() != "":
        eff_layers = int(env_ngl)
    elif large and layers == 18 and os.getenv("TKLLS_FORCE_NGL") != "1":
        # Safe default for 14B on 4 GB VRAM laptop GPUs (RTX A1000)
        eff_layers = 10
    else:
        eff_layers = int(layers)

    ctx_size = int(os.getenv("TKLLS_CTX") or (6144 if large else 8192))
    resolved_adapter = _resolve_adapter(checkpoint, adapter)

    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    args = [
        str(exe), "-m", str(checkpoint), "--host", "127.0.0.1", "--port", str(port),
        "-ngl", str(eff_layers), "-c", str(ctx_size), "-np", "1", "--no-webui", "--no-warmup",
        "--alias", "tklls-qwen",
    ]
    if large and os.getenv("TKLLS_KV_QUANT", "1") != "0":
        args += ["-ctk", "q8_0", "-ctv", "q8_0"]
    if resolved_adapter:
        args += ["--lora", str(resolved_adapter), "--lora-init-without-apply"]

    print(
        f"[LLM] Base: {checkpoint.name} | LoRA: {resolved_adapter.name if resolved_adapter else 'NONE'} "
        f"| ngl={eff_layers} | ctx={ctx_size}",
        flush=True,
    )

    with (folder / "llama-server.log").open("wb") as log:
        proc = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        try:
            deadline = time.monotonic() + 240
            while time.monotonic() < deadline:
                if proc.poll() is not None:
                    raise RuntimeError("llama-server đã thoát. Xem llama-server.log.")
                try:
                    with client.open(base + "/health", timeout=2) as reply:
                        if json.load(reply).get("status") == "ok":
                            break
                except OSError:
                    pass
                time.sleep(.5)
            else:
                raise RuntimeError("Qwen chưa sẵn sàng sau 240 giây. Xem llama-server.log.")

            def generate(prompt, instructions, json_output=False, adapter_scale=1.0, temperature=0.0):
                payload = {"model": "tklls-qwen", "messages": [
                    {"role": "system", "content": instructions}, {"role": "user", "content": prompt}],
                    "temperature": float(temperature), "max_tokens": 1400 if json_output else 3072}
                if temperature > 0:
                    payload["repeat_penalty"] = 1.08
                if json_output:
                    payload["response_format"] = {"type": "json_object"}
                if resolved_adapter:
                    payload["lora"] = [{"id": 0, "scale": 0.0 if json_output else adapter_scale}]
                req = Request(base + "/v1/chat/completions", json.dumps(payload).encode(),
                              {"Content-Type": "application/json"})
                try:
                    with client.open(req, timeout=600) as reply:
                        data = json.load(reply)
                except HTTPError as e:
                    raise ValueError(f"Qwen HTTP {e.code}: {e.read(800).decode(errors='replace')}") from e
                choice = data["choices"][0]
                if choice.get("finish_reason") == "length":
                    raise OutputLimitError("Qwen đã đạt giới hạn token. Hãy chia nhỏ đặc tả.")
                return choice["message"]["content"], data.get("usage", {})
            yield generate
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()


def server_path():
    return Path(os.getenv("LLAMA_SERVER") or shutil.which("llama-server") or
                ROOT.parent / ".eda-tools/llama/llama-server.exe")

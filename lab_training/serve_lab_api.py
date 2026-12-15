#!/usr/bin/env python3
"""serve_lab_api.py — OpenAI-compatible API server chay Qwen2.5-Coder-14B + LoRA (kb4_orpo / kb3_repair) tren GPU Lab 48GB.

Khong can cai them FastAPI/Uvicorn (chi dung Python stdlib + torch/transformers/peft da co san trong env `rtl14b`).
Tu dong tat LoRA khi `response_format.type == "json_object"` hoac `lora[0].scale == 0.0` (lap JSON contract),
va bat `kb4_orpo` khi sinh RTL (hoac `kb3_repair` khi sua loi).

Cach chay tren bcseserver1 (trong tmux):
  CUDA_VISIBLE_DEVICES=2 python lab_training/serve_lab_api.py \
    --model Qwen/Qwen2.5-Coder-14B-Instruct \
    --rtl-adapter ~/vlgdb/outputs/kb4_orpo/adapter \
    --repair-adapter ~/vlgdb/outputs/kb3_lora_repair/adapter \
    --port 8080

Tren Windows mo SSH Tunnel:
  ssh -L 8080:127.0.0.1:8080 research01@bcseserver1
Roi chay:
  $env:TKLLS_REMOTE_URL = "http://127.0.0.1:8080"
  .\\TaoMach.cmd
"""
from __future__ import annotations

import argparse
from contextlib import nullcontext
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import threading
import time

os.environ.setdefault("CUDA_VISIBLE_DEVICES", "2")
os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")


def _extract_json_text(text: str) -> str:
    """Strip markdown fences or surrounding prose when JSON output is requested."""
    raw = (text or "").strip()
    m = re.search(r"```(?:json)?\s*\n?(.*?)```", raw, flags=re.S | re.I)
    if m:
        raw = m.group(1).strip()
    try:
        json.loads(raw)
        return raw
    except Exception:
        s, e = raw.find("{"), raw.rfind("}")
        if s != -1 and e > s:
            cand = raw[s : e + 1]
            try:
                json.loads(cand)
                return cand
            except Exception:
                pass
    return raw


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", type=str, default="Qwen/Qwen2.5-Coder-14B-Instruct")
    ap.add_argument("--rtl-adapter", type=str, default="")
    ap.add_argument("--repair-adapter", type=str, default="")
    ap.add_argument("--precision", choices=["bf16", "nf4"], default="bf16")
    ap.add_argument("--host", type=str, default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8080)
    return ap.parse_args()


def main() -> None:
    args = parse_args()
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

    t0 = time.time()
    print(f"=== Loading {args.model} ({args.precision}) on GPU={os.environ.get('CUDA_VISIBLE_DEVICES')} ===", flush=True)
    tokenizer = AutoTokenizer.from_pretrained(args.model, trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    model_kwargs = {
        "dtype": torch.bfloat16,
        "device_map": "auto",
        "trust_remote_code": True,
    }
    if args.precision == "nf4":
        model_kwargs["quantization_config"] = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.bfloat16,
            bnb_4bit_use_double_quant=True,
        )

    model = AutoModelForCausalLM.from_pretrained(args.model, **model_kwargs)
    has_rtl = False
    has_repair = False

    if args.rtl_adapter and Path(args.rtl_adapter).exists():
        print(f"Loading RTL LoRA ('rtl'): {args.rtl_adapter}", flush=True)
        model = PeftModel.from_pretrained(model, args.rtl_adapter, adapter_name="rtl")
        has_rtl = True
    if args.repair_adapter and Path(args.repair_adapter).exists():
        print(f"Loading Repair LoRA ('repair'): {args.repair_adapter}", flush=True)
        if has_rtl:
            model.load_adapter(args.repair_adapter, adapter_name="repair")
        else:
            model = PeftModel.from_pretrained(model, args.repair_adapter, adapter_name="repair")
        has_repair = True

    model.eval()
    vram_gb = round(torch.cuda.memory_allocated() / 1e9, 2) if torch.cuda.is_available() else 0.0
    print(
        f"[READY] Loaded in {time.time() - t0:.1f}s | VRAM={vram_gb} GB | "
        f"rtl_lora={has_rtl} | repair_lora={has_repair} | http://{args.host}:{args.port}",
        flush=True,
    )

    gpu_lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *a):
            pass

        def _send_json(self, code: int, obj: dict) -> None:
            body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path.startswith("/health"):
                self._send_json(200, {"status": "ok", "model": args.model, "rtl_lora": has_rtl, "repair_lora": has_repair})
            elif self.path.startswith("/v1/models"):
                self._send_json(200, {"object": "list", "data": [{"id": "tklls-qwen", "object": "model"}]})
            else:
                self._send_json(404, {"error": "not found"})

        def do_POST(self):
            if not self.path.startswith("/v1/chat/completions"):
                self._send_json(404, {"error": "unsupported endpoint"})
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                req = json.loads(self.rfile.read(length).decode("utf-8"))
            except Exception as exc:
                self._send_json(400, {"error": f"invalid json: {exc}"})
                return

            messages = req.get("messages") or []
            temperature = float(req.get("temperature", 0.0))
            max_tokens = int(req.get("max_tokens", 2048))
            repeat_penalty = float(req.get("repeat_penalty", 1.0))
            is_json = (req.get("response_format") or {}).get("type") == "json_object"

            # Quyet dinh bat/tat LoRA dong theo yeu cau
            req_model = str(req.get("model") or "").strip()
            lora_spec = req.get("lora") or []
            req_adapter = str(req.get("adapter_name") or "").strip()
            use_scale = 0.0 if is_json else 1.0
            if lora_spec and isinstance(lora_spec, list) and isinstance(lora_spec[0], dict):
                use_scale = float(lora_spec[0].get("scale", use_scale))

            # Nhan dien tu dong prompt sua loi neu co repair adapter
            user_txt = "\n".join(str(m.get("content", "")) for m in messages if m.get("role") == "user")
            is_repair_prompt = (
                "SPEC2RTL_FAIL" in user_txt
                or "Repair this RTL:" in user_txt
                or "Previous attempt failed with:" in user_txt
                or "Buggy RTL" in user_txt
                or "sửa lỗi" in user_txt.lower()
            )

            with gpu_lock:
                t_start = time.perf_counter()
                chat_prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
                inputs = tokenizer(chat_prompt, return_tensors="pt").to(model.device)
                prompt_tokens = int(inputs["input_ids"].shape[1])

                adapter_used = "base"
                force_base = is_json or use_scale <= 0.0 or req_adapter == "base" or req_model in (args.model, "base")
                if (has_rtl or has_repair) and not force_base:
                    if has_rtl and req_adapter == "rtl":
                        model.set_adapter("rtl")
                        adapter_used = "rtl"
                    elif has_repair and (
                        req_adapter == "repair"
                        or req_model == "repair"
                        or (not req_adapter and req_model in ("", "tklls-qwen") and is_repair_prompt)
                    ):
                        model.set_adapter("repair")
                        adapter_used = "repair"
                    elif has_rtl:
                        model.set_adapter("rtl")
                        adapter_used = "rtl"
                    elif has_repair:
                        model.set_adapter("repair")
                        adapter_used = "repair"
                    ctx = nullcontext()
                elif has_rtl or has_repair:
                    ctx = model.disable_adapter()
                else:
                    ctx = nullcontext()

                gen_kwargs = {
                    "max_new_tokens": max_tokens,
                    "pad_token_id": tokenizer.pad_token_id,
                    "do_sample": temperature > 0.0,
                }
                if temperature > 0.0:
                    gen_kwargs["temperature"] = temperature
                    gen_kwargs["top_p"] = 0.92
                if repeat_penalty > 1.0:
                    gen_kwargs["repetition_penalty"] = repeat_penalty

                t_gen0 = time.perf_counter()
                with torch.no_grad(), ctx:
                    out_ids = model.generate(**inputs, **gen_kwargs)
                t_gen1 = time.perf_counter()

                new_ids = out_ids[0][prompt_tokens:]
                comp_tokens = int(len(new_ids))
                finish_reason = "length" if comp_tokens >= max_tokens else "stop"
                text = tokenizer.decode(new_ids, skip_special_tokens=True).strip()
                if is_json:
                    text = _extract_json_text(text)

                total_s = t_gen1 - t_start
                gen_s = max(1e-4, t_gen1 - t_gen0)
                tps = comp_tokens / gen_s
                print(
                    f"[REQ] mode={'JSON' if is_json else 'RTL'} | adapter={adapter_used} | temp={temperature:.2f} | "
                    f"in={prompt_tokens} out={comp_tokens} | {total_s:.2f}s ({tps:.1f} tok/s) | {finish_reason}",
                    flush=True,
                )

                self._send_json(
                    200,
                    {
                        "id": f"chatcmpl-{int(time.time() * 1000)}",
                        "object": "chat.completion",
                        "model": "tklls-qwen",
                        "choices": [
                            {
                                "index": 0,
                                "message": {"role": "assistant", "content": text},
                                "finish_reason": finish_reason,
                            }
                        ],
                        "usage": {
                            "prompt_tokens": prompt_tokens,
                            "completion_tokens": comp_tokens,
                            "total_tokens": prompt_tokens + comp_tokens,
                        },
                        "timings": {
                            "total_sec": round(total_s, 3),
                            "decode_tok_per_sec": round(tps, 2),
                            "adapter": adapter_used,
                        },
                    },
                )

    server = ThreadingHTTPServer((args.host, args.port), Handler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping lab API server...", flush=True)
    finally:
        server.server_close()


if __name__ == "__main__":
    main()

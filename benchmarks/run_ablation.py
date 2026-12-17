"""
Module: benchmarks/run_ablation.py
Mô tả: Ablation study 4 cấu hình tăng dần cho bài báo workshop (xem
docs/PAPER_OUTLINE_WORKSHOP.md, Bảng 2):

    A_base           : Qwen2.5-Coder gốc (base), không RAG, không reflection
    B_distilled      : + LoRA SFT+DPO (adapter --adapter), không RAG
    C_distilled_rag  : + Hybrid RAG top-2
    D_full           : + Reflection (repair cards + luật Verilog-2001, <=3 vòng)

Nguyên tắc khoa học áp dụng trong script này:
  1. KHÔNG fallback sang RTLGenerator khi model lỗi — ghi nhận gen_failed để
     không trộn kết quả template-based vào kết quả của LLM.
  2. Chấm điểm bằng golden testbench nếu có (trường `golden_tb` trong file
     benchmark hoặc thư mục --golden-tb-dir tải từ upstream VerilogEval/RTLLM).
     Nếu không có golden TB: chỉ chạy khi --use-self-tb (testbench tự sinh,
     tb_source="self_generated" sẽ được ghi rõ trong kết quả); nếu không,
     functional_pass = null (không suy diễn).
  3. Reflection chạy trên BẢN SAO reflection_db.json trong thư mục làm việc
     của từng task -> các cấu hình không học chéo nhau qua repair cards.
  4. --decontaminate: loại khỏi kho RAG mọi mẫu trùng tên module / trùng
     MD5 golden_rtl với tập test, trước khi khởi tạo KnowledgeMatcher.

Backend sinh mã:
  --backend pytorch      : nạp model 1 lần/cấu hình (base hoặc base+adapter).
  --backend pregenerated : đọc file có sẵn <dir>/<config>/<task_id>.v
                           (dùng để kiểm thử pipeline chấm điểm mà không cần GPU).

Ví dụ:
  # Kiểm thử pipeline chấm điểm bằng golden RTL làm "dự đoán" cho cấu hình D:
  python benchmarks/run_ablation.py --backend pregenerated \
      --pregen-dir benchmarks/pregen_golden --configs D_full --limit 3

  # Ablation thật trên GPU (cần tải golden TB upstream vào --golden-tb-dir):
  python benchmarks/run_ablation.py --backend pytorch --decontaminate \
      --golden-tb-dir data/golden_tb --adapter models/qwen2.5_14b_verilog_dpo
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import time

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT_DIR = os.path.join(ROOT, "agent")
for _p in (ROOT, AGENT_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

CONFIGS = {
    "A_base":          {"distilled": False, "rag": False, "reflection": False},
    "B_distilled":     {"distilled": True,  "rag": False, "reflection": False},
    "C_distilled_rag": {"distilled": True,  "rag": True,  "reflection": False},
    "D_full":          {"distilled": True,  "rag": True,  "reflection": True},
}

SYSTEM_PROMPT = (
    "Bạn là chuyên gia thiết kế vi mạch kỹ thuật số (Hardware Digital IC Architect). "
    "Hãy chuyển đổi đặc tả yêu cầu thành mã Verilog synthesizable chuẩn IEEE 1364-2001. "
    "Tuyệt đối không để chốt ẩn (inferred latches), không để chân lơ lửng (dangling pins) "
    "và luôn sử dụng phép gán non-blocking (<=) cho logic tuần tự."
)


# --------------------------------------------------------------------------- #
# Sinh mã (generation)
# --------------------------------------------------------------------------- #
class PyTorchGenerator:
    """Nạp model 1 lần cho mỗi trạng thái distilled/base; KHÔNG fallback template."""

    def __init__(self, adapter_dir):
        self.adapter_dir = adapter_dir
        self._cache = {}  # distilled_bool -> (model, tokenizer, device) hoặc Exception

    def _load(self, distilled):
        if distilled in self._cache:
            cached = self._cache[distilled]
            if isinstance(cached, Exception):
                raise cached
            return cached
        try:
            import torch
            from transformers import AutoModelForCausalLM, AutoTokenizer

            base_name = "Qwen/Qwen2.5-Coder-14B-Instruct"
            if distilled:
                cfg_path = os.path.join(self.adapter_dir, "adapter_config.json")
                with open(cfg_path, encoding="utf-8") as f:
                    base_name = json.load(f).get("base_model_name_or_path", base_name)
            device = "cuda" if torch.cuda.is_available() else "cpu"
            tokenizer = AutoTokenizer.from_pretrained(self.adapter_dir if distilled else base_name)
            kwargs = {"low_cpu_mem_usage": True}
            if device == "cuda":
                kwargs.update(torch_dtype="auto", device_map="auto")
            model = AutoModelForCausalLM.from_pretrained(base_name, **kwargs)
            if distilled:
                from peft import PeftModel
                model = PeftModel.from_pretrained(model, self.adapter_dir)
            model.eval()
            self._cache[distilled] = (model, tokenizer, device)
            return self._cache[distilled]
        except Exception as exc:  # ghi nhận, không fallback
            self._cache[distilled] = exc
            raise

    def generate(self, spec_text, rag_context, distilled):
        import torch

        model, tokenizer, device = self._load(distilled)
        user_message = spec_text
        if rag_context and rag_context.strip():
            user_message += f"\n\n### Thiết kế tham khảo từ kho tri thức (RAG):\n{rag_context.strip()}"
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ]
        prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        inputs = tokenizer([prompt], return_tensors="pt").to(device)
        with torch.no_grad():
            out_ids = model.generate(
                **inputs, max_new_tokens=1024, temperature=0.2, top_p=0.9, do_sample=True,
            )
        return tokenizer.decode(out_ids[0][len(inputs.input_ids[0]):], skip_special_tokens=True)


def extract_verilog(text):
    """Trích khối module...endmodule từ output thô của LLM, hoặc None."""
    if not text:
        return None
    fenced = re.search(r"```(?:verilog|systemverilog)?\s*(.*?)```", text, re.DOTALL | re.IGNORECASE)
    candidate = fenced.group(1) if fenced else text
    # Lấy từ module đầu tiên tới endmodule CUỐI CÙNG để giữ các module con
    # (thiết kế nhiều module như RTLLM adder_16bit gồm add8/add4/add2/add1).
    match = re.search(r"\bmodule\b.*\bendmodule\b", candidate, re.DOTALL | re.IGNORECASE)
    return match.group(0) if match else None


# --------------------------------------------------------------------------- #
# Decontamination cho RAG (mức tên module + MD5 golden_rtl)
# --------------------------------------------------------------------------- #
def build_filtered_kb(tasks, work_root):
    """Trả về (db_path, teacher_path, số mẫu bị loại) sau khi lọc trùng với tập test."""
    test_names = {(t.get("module_name") or t.get("name") or "").lower() for t in tasks}
    test_ids = {(t.get("id") or "").lower() for t in tasks}
    test_hashes = {
        hashlib.md5((t.get("golden_rtl") or "").strip().encode("utf-8")).hexdigest()
        for t in tasks if t.get("golden_rtl")
    }

    def contaminated(entry):
        name = (entry.get("module_name") or entry.get("name") or "").lower()
        eid = (entry.get("id") or "").lower()
        code_hash = hashlib.md5((entry.get("golden_rtl") or "").strip().encode("utf-8")).hexdigest()
        return name in test_names or eid in test_ids or code_hash in test_hashes

    os.makedirs(work_root, exist_ok=True)
    removed, paths = {}, {}
    sources = {
        "hardware_db": os.path.join(ROOT, "knowledge_base", "hardware_db.json"),
        "teacher": os.path.join(ROOT, "training", "dataset_teacher_distilled.json"),
    }
    for key, src in sources.items():
        dest = None
        if os.path.exists(src):
            with open(src, encoding="utf-8") as f:
                data = json.load(f)
            kept = [e for e in data if not contaminated(e)]
            removed[key] = len(data) - len(kept)
            dest = os.path.join(work_root, f"{key}_decontaminated.json")
            with open(dest, "w", encoding="utf-8") as f:
                json.dump(kept, f, ensure_ascii=False)
        paths[key] = dest
    return paths["hardware_db"], paths["teacher"], removed


# --------------------------------------------------------------------------- #
# Testbench: golden (ưu tiên) -> thư mục ngoài -> tự sinh (phải bật cờ rõ ràng)
# --------------------------------------------------------------------------- #
def resolve_testbench(task, rtl_path, workdir, golden_tb_dir, use_self_tb, tb_generator_cls):
    """Trả về (tb_path, tb_top_module, tb_source) hoặc (None, None, 'none')."""
    module = task.get("module_name") or task.get("name") or "dut"
    golden_code = (task.get("golden_tb") or "").strip()
    if golden_code:
        path = os.path.join(workdir, f"tb_{module}.v")
        with open(path, "w", encoding="utf-8") as f:
            f.write(golden_code)
        return path, _top_module(golden_code, f"tb_{module}"), "golden_tb_field"
    if golden_tb_dir:
        for cand in (f"{task.get('id')}.v", f"tb_{module}.v", f"{module}.v", f"{module}_tb.v"):
            path = os.path.join(golden_tb_dir, cand)
            if os.path.exists(path):
                with open(path, encoding="utf-8", errors="replace") as f:
                    code = f.read()
                # Copy TB vào workdir (kèm file dữ liệu $readmemh nếu có trong
                # <task_id>_assets/) để đường dẫn tương đối của $readmemh đúng.
                local_tb = os.path.join(workdir, f"tb_{module}.v")
                with open(local_tb, "w", encoding="utf-8") as f:
                    f.write(code)
                asset_dir = os.path.join(golden_tb_dir, f"{task.get('id')}_assets")
                if os.path.isdir(asset_dir):
                    for fname in os.listdir(asset_dir):
                        src_file = os.path.join(asset_dir, fname)
                        if os.path.isfile(src_file):
                            shutil.copyfile(src_file, os.path.join(workdir, fname))
                return local_tb, _top_module(code, f"tb_{module}"), "golden_tb_dir"
    if use_self_tb:
        generator = tb_generator_cls(workdir)
        _name, tb_path = generator.generate_tb_from_spec(
            spec_text=task.get("spec") or "", rtl_path=rtl_path)
        if tb_path and os.path.exists(tb_path):
            with open(tb_path, encoding="utf-8", errors="replace") as f:
                code = f.read()
            return tb_path, _top_module(code, f"tb_{module}"), "self_generated"
    return None, None, "none"


def _top_module(code, default):
    # Ưu tiên module testbench (tb, tb_<...>, *_tb) — golden TB upstream còn chứa
    # cả module stimulus_gen đứng trước module tb chính.
    match = re.search(r"^\s*module\s+(tb[A-Za-z0-9_]*)\s*(?:#\(|\()", code, re.MULTILINE)
    if match:
        return match.group(1)
    match = re.search(r"^\s*module\s+([A-Za-z_][A-Za-z0-9_]*)", code, re.MULTILINE)
    return match.group(1) if match else default


# --------------------------------------------------------------------------- #
# Đánh giá 1 task x 1 cấu hình
# --------------------------------------------------------------------------- #
def evaluate_task(task, cfg_name, cfg, generator, rag_matcher, args, simulator_cls,
                  reflection_cls, linter_cls, enforcer_cls, analyzer_cls, tb_gen_cls):
    from spec_analyzer import SpecAnalyzer  # noqa: F401  (đảm bảo import được)

    module = task.get("module_name") or task.get("name") or "dut"
    spec_text = task.get("spec") or ""
    workdir = os.path.join(args.workdir, cfg_name, task["id"])
    os.makedirs(workdir, exist_ok=True)
    record = {
        "task_id": task["id"], "module": module, "source": task.get("source"),
        "category": task.get("category"), "config": cfg_name,
        "gen_ok": False, "valid_extraction": False, "lint_clean": None,
        "tb_source": "none", "pass_at_1": None, "final_pass": None,
        "sim_stage": None, "gen_error": None, "eval_time_s": 0.0,
    }
    start = time.time()
    try:
        # --- Sinh mã ----------------------------------------------------- #
        rag_context = ""
        if cfg["rag"] and rag_matcher is not None:
            rag_context = rag_matcher.format_rag_context(spec_text, top_k=2) or ""
        record["rag_context_chars"] = len(rag_context)

        if args.backend == "pregenerated":
            pregen = None
            for cand in (f"{task['id']}.v", f"{module}.v"):
                path = os.path.join(args.pregen_dir, cfg_name, cand)
                if os.path.exists(path):
                    with open(path, encoding="utf-8", errors="replace") as f:
                        pregen = f.read()
                    break
            if pregen is None:
                raise FileNotFoundError(f"thiếu file pregenerated cho {cfg_name}/{task['id']}")
            raw_output = pregen
        else:
            raw_output = generator.generate(spec_text, rag_context, cfg["distilled"])
        record["gen_ok"] = True

        code = extract_verilog(raw_output)
        if not code:
            record["gen_error"] = "không trích được module...endmodule"
            return record
        record["valid_extraction"] = True

        # --- Hậu xử lý chung cho mọi cấu hình (công bố trong bài) -------- #
        code = linter_cls.sanitize_verilog_code(code)
        try:
            ports = analyzer_cls(spec_text).extract_ports()
            if ports:
                code = enforcer_cls.enforce(code, ports)
        except Exception:
            pass
        lint = linter_cls.lint_check(code)
        record["lint_clean"] = bool(lint.get("valid"))
        record["lint_issues"] = lint.get("issues", [])[:10]

        rtl_path = os.path.join(workdir, f"{module}.v")
        with open(rtl_path, "w", encoding="utf-8") as f:
            f.write(code)

        # --- Testbench + mô phỏng --------------------------------------- #
        tb_path, tb_top, tb_source = resolve_testbench(
            task, rtl_path, workdir, args.golden_tb_dir, args.use_self_tb, tb_gen_cls)
        record["tb_source"] = tb_source
        if not tb_path:
            return record  # chỉ có extraction + lint; functional = null

        # Golden TB của VerilogEval khởi tạo DUT dưới tên TopModule: đổi tên
        # module đầu tiên của ứng viên cho khớp, nếu TB yêu cầu như vậy.
        try:
            with open(tb_path, encoding="utf-8", errors="replace") as f:
                tb_text = f.read()
            if re.search(r"\bTopModule\s+[A-Za-z_]\w*\s*\(", tb_text):
                renamed, n_sub = re.subn(
                    r"^(\s*module\s+)[A-Za-z_][A-Za-z0-9_]*", r"\g<1>TopModule",
                    code, count=1, flags=re.MULTILINE)
                if n_sub:
                    code = renamed
                    with open(rtl_path, "w", encoding="utf-8") as f:
                        f.write(code)
                    record["renamed_top_to"] = "TopModule"
        except Exception:
            pass

        simulator = simulator_cls(workdir)
        first = simulator.run_flow([rtl_path, tb_path], top_module=tb_top)
        record["pass_at_1"] = bool(first.get("success"))
        record["sim_stage"] = first.get("stage")
        record["final_pass"] = record["pass_at_1"]

        if cfg["reflection"] and not record["pass_at_1"]:
            # Cách ly repair cards: dùng bản sao DB trong workdir của task này.
            db_copy = os.path.join(workdir, "reflection_db_copy.json")
            default_db = os.path.join(ROOT, "knowledge_base", "reflection_db.json")
            if os.path.exists(default_db):
                shutil.copyfile(default_db, db_copy)
            agent = reflection_cls(simulator, db_path=db_copy)
            result = agent.execute_closed_loop_flow(
                [rtl_path, tb_path], top_module=tb_top, max_retries=args.max_retries)
            record["final_pass"] = bool(result.get("success"))
            record["sim_stage"] = result.get("stage")
        return record
    except Exception as exc:
        record["gen_error"] = f"{type(exc).__name__}: {exc}"
        return record
    finally:
        record["eval_time_s"] = round(time.time() - start, 2)


def summarize(records):
    summary = {}
    for cfg_name in CONFIGS:
        recs = [r for r in records if r["config"] == cfg_name]
        evaluated = [r for r in recs if r["tb_source"] != "none"]
        def rate(key, subset):
            vals = [r[key] for r in subset if r.get(key) is not None]
            return (f"{sum(vals)}/{len(vals)} ({100.0 * sum(vals) / len(vals):.1f}%)"
                    if vals else "0/0 (n/a)")
        summary[cfg_name] = {
            "n_tasks": len(recs),
            "gen_ok": rate("gen_ok", recs),
            "valid_extraction": rate("valid_extraction", recs),
            "lint_clean": rate("lint_clean", recs),
            "evaluated_with_tb": len(evaluated),
            "tb_sources": sorted({r["tb_source"] for r in evaluated}),
            "pass_at_1": rate("pass_at_1", evaluated),
            "final_pass": rate("final_pass", evaluated),
        }
    return summary


def main():
    parser = argparse.ArgumentParser(description="Ablation 4 cấu hình Spec2RTL (Bảng 2 bài báo)")
    parser.add_argument("--benchmark", default=os.path.join(ROOT, "benchmarks", "ablation_eval.json"))
    parser.add_argument("--configs", nargs="+", default=list(CONFIGS), choices=list(CONFIGS))
    parser.add_argument("--backend", choices=["pytorch", "pregenerated"], default="pytorch")
    parser.add_argument("--adapter", default=os.path.join(ROOT, "models", "qwen2.5_14b_verilog_dpo"))
    parser.add_argument("--pregen-dir", default="")
    parser.add_argument("--golden-tb-dir", default="", help="Thư mục chứa golden TB upstream (ưu tiên cao nhất)")
    parser.add_argument("--use-self-tb", action="store_true",
                        help="Cho phép testbench tự sinh khi không có golden TB (ghi rõ tb_source=self_generated)")
    parser.add_argument("--decontaminate", action="store_true",
                        help="Loại mẫu trùng tên/MD5 với tập test khỏi kho RAG trước khi chạy cấu hình có RAG")
    parser.add_argument("--vector-backend", default="lsa", help="knowledge_matcher vector backend (mặc định lsa = offline xác định)")
    parser.add_argument("--max-retries", type=int, default=3)
    parser.add_argument("--limit", type=int, default=0, help="Giới hạn số task (0 = tất cả) — dùng để kiểm thử")
    parser.add_argument("--workdir", default=os.path.join(ROOT, "benchmarks", "ablation_work"))
    parser.add_argument("--out-prefix", default=os.path.join(ROOT, "benchmarks", "ablation_results"))
    args = parser.parse_args()

    if args.backend == "pregenerated" and not args.pregen_dir:
        parser.error("--backend pregenerated cần --pregen-dir")

    with open(args.benchmark, encoding="utf-8") as f:
        tasks = json.load(f)
    if args.limit:
        tasks = tasks[:args.limit]

    # --- Kho RAG (tùy chọn decontamination) ------------------------------ #
    rag_matcher = None
    decontamination = None
    if any(CONFIGS[c]["rag"] for c in args.configs):
        from knowledge_matcher import KnowledgeMatcher
        db_path = teacher_path = None
        if args.decontaminate:
            db_path, teacher_path, decontamination = build_filtered_kb(
                tasks, os.path.join(args.workdir, "_decontaminated_kb"))
            print(f"[*] Decontamination: đã loại {decontamination} mẫu khỏi kho RAG.")
        rag_matcher = KnowledgeMatcher(db_path=db_path, teacher_path=teacher_path,
                                       vector_backend=args.vector_backend)

    generator = PyTorchGenerator(args.adapter) if args.backend == "pytorch" else None

    from simulator import EDASimulator
    from reflection_loop import ReflectionAgent
    from verilog_linter import VerilogLinter
    from rtl_generator import RTLPortEnforcer
    from spec_analyzer import SpecAnalyzer
    from tb_generator import TBGenerator

    records = []
    for cfg_name in args.configs:
        print(f"\n===== Cấu hình {cfg_name}: {CONFIGS[cfg_name]} =====")
        for task in tasks:
            record = evaluate_task(
                task, cfg_name, CONFIGS[cfg_name], generator, rag_matcher, args,
                EDASimulator, ReflectionAgent, VerilogLinter, RTLPortEnforcer,
                SpecAnalyzer, TBGenerator)
            status = ("PASS@1" if record.get("pass_at_1")
                      else "PASS(final)" if record.get("final_pass")
                      else "FAIL" if record.get("pass_at_1") is not None
                      else record.get("gen_error") or "no_tb")
            print(f"  [{record['task_id']}] {record['module']}: {status} "
                  f"(tb={record['tb_source']}, {record['eval_time_s']}s)")
            records.append(record)

    summary = summarize(records)
    meta = {
        "benchmark": args.benchmark, "n_tasks": len(tasks), "backend": args.backend,
        "adapter": args.adapter if args.backend == "pytorch" else None,
        "decontaminate": args.decontaminate, "decontamination_removed": decontamination,
        "use_self_tb": args.use_self_tb, "max_retries": args.max_retries,
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    with open(args.out_prefix + ".json", "w", encoding="utf-8") as f:
        json.dump({"meta": meta, "summary": summary, "records": records}, f,
                  ensure_ascii=False, indent=2)

    lines = [
        "# Bảng 2 — Ablation 4 cấu hình (tự sinh từ benchmarks/run_ablation.py)",
        "",
        f"- Backend: `{args.backend}` | Số task: {len(tasks)} | Decontaminate: {args.decontaminate} "
        f"| Self-TB: {args.use_self_tb} | Reflection retries: {args.max_retries}",
        "",
        "| Cấu hình | Gen OK | Extraction hợp lệ | Lint sạch | Có TB chấm | Pass@1 | Final Pass | Nguồn TB |",
        "|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for cfg_name in args.configs:
        s = summary[cfg_name]
        lines.append(
            f"| {cfg_name} | {s['gen_ok']} | {s['valid_extraction']} | {s['lint_clean']} "
            f"| {s['evaluated_with_tb']} | {s['pass_at_1']} | {s['final_pass']} "
            f"| {', '.join(s['tb_sources']) or 'none'} |")
    lines.append("")
    lines.append("> Pass@1/Final Pass tính trên tập task có testbench chấm được "
                 "(cột 'Có TB chấm'); extraction/lint tính trên toàn bộ task.")
    with open(args.out_prefix + ".md", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"\n[*] Đã ghi {args.out_prefix}.json và {args.out_prefix}.md")
    print("\n".join(lines))


if __name__ == "__main__":
    main()

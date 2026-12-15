#!/usr/bin/env python3
"""05_eval_and_export.py — Danh gia so sanh da kich ban (Static + Differential Functional Simulation vvp).

Su dung:
  python lab_training/05_eval_and_export.py \
    --model Qwen/Qwen2.5-Coder-14B-Instruct \
    --benchmark lab_training/prepared/benchmark_heldout.jsonl \
    --adapters base=NONE kb1=outputs/kb1_sft_bf16/adapter kb4=outputs/kb4_orpo/adapter \
    --out outputs/eval_comparison.json
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import json
import os
from pathlib import Path
import sys
import time

os.environ.setdefault("CUDA_VISIBLE_DEVICES", "2")
os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from eda_verifier import verify_candidate

SYSTEM_RTL = (
    "Write synthesizable IEEE 1364-2001 Verilog for Quartus II. Preserve the exact "
    "module name, port widths, reset type, and cycle behavior. Return only a single RTL module."
)


def evaluate_one(
    base_model,
    tokenizer,
    adapter_path: str,
    items: list[dict],
    max_new_tokens: int,
    run_sim: bool = True,
) -> dict:
    import torch
    from peft import PeftModel
    from tqdm import tqdm

    model = base_model
    is_peft = False
    if adapter_path and adapter_path.upper() != "NONE":
        if not Path(adapter_path).exists():
            return {"error": f"Adapter not found: {adapter_path}"}
        model = PeftModel.from_pretrained(base_model, adapter_path)
        is_peft = True
    model.eval()

    total = len(items)
    compile_ok = 0
    lint_ok = 0
    clean_fmt = 0
    static_passed = 0
    passed_all = 0
    ref_total = 0
    sim_ran_cnt = 0
    sim_ok_cnt = 0
    reward_sum = 0.0
    by_group: dict[str, dict[str, int]] = defaultdict(
        lambda: {"n": 0, "static": 0, "overall": 0, "sim_ran": 0, "sim_ok": 0, "ref_n": 0}
    )
    t0 = time.time()
    details = []

    for item in tqdm(items, desc=f"Eval {Path(adapter_path).parent.name if is_peft else 'base'}"):
        msgs = [
            {"role": "system", "content": SYSTEM_RTL},
            {"role": "user", "content": item["prompt"]},
        ]
        chat_prompt = tokenizer.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
        inputs = tokenizer(chat_prompt, return_tensors="pt").to(model.device)
        with torch.no_grad():
            out_ids = model.generate(
                **inputs,
                max_new_tokens=max_new_tokens,
                do_sample=False,
                pad_token_id=tokenizer.pad_token_id,
            )
        gen = tokenizer.decode(out_ids[0][inputs["input_ids"].shape[1] :], skip_special_tokens=True).strip()
        has_ref = bool((item.get("reference_rtl") or "").strip())
        res = verify_candidate(
            gen,
            expected_top=item.get("top", ""),
            reference_rtl=item.get("reference_rtl", ""),
            run_sim=run_sim,
        )
        compile_ok += int(res["compile_ok"])
        lint_ok += int(res["lint_ok"])
        clean_fmt += int(res["clean_format"])
        static_passed += int(res["static_passed"])
        passed_all += int(res["passed"])
        if has_ref:
            ref_total += 1
        if res["sim_ran"]:
            sim_ran_cnt += 1
            sim_ok_cnt += int(res["sim_ok"])
        reward_sum += res["reward"]

        grp = item.get("group") or "other"
        g = by_group[grp]
        g["n"] += 1
        g["static"] += int(res["static_passed"])
        g["overall"] += int(res["passed"])
        g["ref_n"] += int(has_ref)
        g["sim_ran"] += int(res["sim_ran"])
        g["sim_ok"] += int(res["sim_ok"])

        details.append({
            "id": item["id"],
            "group": grp,
            "passed": res["passed"],
            "static_passed": res["static_passed"],
            "compile_ok": res["compile_ok"],
            "lint_ok": res["lint_ok"],
            "clean_format": res["clean_format"],
            "port_match": res["port_match"],
            "sim_ran": res["sim_ran"],
            "sim_ok": res["sim_ok"],
            "sim_status": res["sim_status"],
            "sim_match_ratio": res["sim_match_ratio"],
            "reward": res["reward"],
            "error": res["error"],
        })

    if is_peft:
        model.unload()
        del model
        torch.cuda.empty_cache()

    elapsed = round(time.time() - t0, 1)
    # FuncPass (strict): so bai PASS mo phong chuc nang / tong so bai co reference_rtl
    func_strict_rate = round(100.0 * sim_ok_cnt / max(1, ref_total), 2) if ref_total else 0.0
    func_sim_rate = round(100.0 * sim_ok_cnt / max(1, sim_ran_cnt), 2) if sim_ran_cnt else 0.0
    return {
        "total": total,
        "ref_total": ref_total,
        "sim_ran": sim_ran_cnt,
        "sim_ok": sim_ok_cnt,
        "pass_rate": round(100.0 * passed_all / max(1, total), 2),
        "static_pass_rate": round(100.0 * static_passed / max(1, total), 2),
        "func_pass_strict_rate": func_strict_rate,
        "func_pass_on_simulated_rate": func_sim_rate,
        "compile_rate": round(100.0 * compile_ok / max(1, total), 2),
        "lint_rate": round(100.0 * lint_ok / max(1, total), 2),
        "clean_format_rate": round(100.0 * clean_fmt / max(1, total), 2),
        "avg_reward": round(reward_sum / max(1, total), 4),
        "elapsed_sec": elapsed,
        "by_group": dict(by_group),
        "details": details,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", type=str, default="Qwen/Qwen2.5-Coder-14B-Instruct")
    ap.add_argument("--benchmark", type=Path, required=True)
    ap.add_argument("--adapters", nargs="+", required=True, help="Dang name=path (hoac base=NONE)")
    ap.add_argument("--max-items", type=int, default=0, help="0 = danh gia toan bo")
    ap.add_argument("--max-new-tokens", type=int, default=768)
    ap.add_argument("--no-sim", action="store_true", help="Chi cham static, bo qua mo phong vvp")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

    items = [json.loads(x) for x in args.benchmark.read_text(encoding="utf-8").splitlines() if x.strip()]
    if args.max_items > 0:
        items = items[: args.max_items]

    tokenizer = AutoTokenizer.from_pretrained(args.model, trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    bnb = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.bfloat16,
        bnb_4bit_use_double_quant=True,
    )
    base_model = AutoModelForCausalLM.from_pretrained(
        args.model,
        quantization_config=bnb,
        device_map="auto",
        trust_remote_code=True,
    )

    results = {}
    for spec in args.adapters:
        if "=" not in spec:
            raise ValueError(f"Invalid --adapters entry (expected name=path): {spec}")
        name, path = spec.split("=", 1)
        results[name] = evaluate_one(base_model, tokenizer, path, items, args.max_new_tokens, run_sim=not args.no_sim)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\n| Scenario | OverallPass (%) | FuncPass@1 (vvp) | StaticPass (%) | Compile (%) | Lint (%) | CleanFmt (%) | Avg Reward | Time (s) |")
    print("| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for name, r in results.items():
        if "error" in r:
            print(f"| {name} | ERROR: {r['error']} | | | | | | | |")
        else:
            fp = f"{r['func_pass_strict_rate']:.2f}% ({r['sim_ok']}/{r['ref_total']})"
            print(
                f"| {name} | {r['pass_rate']:.2f} | {fp} | {r['static_pass_rate']:.2f} | "
                f"{r['compile_rate']:.2f} | {r['lint_rate']:.2f} | "
                f"{r['clean_format_rate']:.2f} | {r['avg_reward']:.4f} | {r['elapsed_sec']} |"
            )

    print("\n### Breakdown theo nhom benchmark:")
    for name, r in results.items():
        if "by_group" not in r:
            continue
        parts = []
        for grp, g in sorted(r["by_group"].items()):
            if g["ref_n"] > 0:
                parts.append(f"{grp}: func={g['sim_ok']}/{g['ref_n']} static={g['static']}/{g['n']}")
            else:
                parts.append(f"{grp}: static={g['static']}/{g['n']}")
        print(f"- **{name}**: " + " | ".join(parts))

    print(f"\n[DONE] Saved detailed comparison to: {args.out}")


if __name__ == "__main__":
    main()

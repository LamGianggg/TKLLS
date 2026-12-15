#!/usr/bin/env python3
"""01_prepare_datasets.py — Chuan hoa du lieu da kich ban (Zero-Leakage) cho Lab 48GB VRAM.

Tao ra:
  - benchmark_heldout.jsonl : Bo danh gia co dinh giu rieng (parametric widths 7/13/23/40 + distilled_val + benchmarks/)
  - sft_stage1_easy.jsonl   : Pha 1 Curriculum (to hop, tham so hoa, counter/shift co ban)
  - sft_stage2_hard.jsonl   : Pha 2 Curriculum (FSM, FIFO, UART/SPI, Teacher-Distilled, Clean-1000, RAG-augmented)
  - sft_all.jsonl           : Tap hop can bang cho KB1 Baseline SFT
  - val_rtl.jsonl           : Tap validation tinh loss khi train SFT
  - sft_repair.jsonl        : Tap sua loi (Buggy RTL + Error Log -> Fixed RTL) cho KB3
  - sft_planner.jsonl       : Tap lap hop dong JSON (Spec -> contract.json) neu co model_runs/
  - orpo_prompts.jsonl      : Tap prompt cho EDA Rejection Sampling (KB4)
  - grpo_prompts.jsonl      : Tap prompt cho Online GRPO/RLVR (KB5)
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import random
import re

SYSTEM_RTL = (
    "Write synthesizable IEEE 1364-2001 Verilog for Quartus II. Preserve the exact "
    "module name, port widths, reset type, and cycle behavior. Return only a single RTL module."
)

SYSTEM_REPAIR = (
    "You are an expert Verilog-2001 RTL debugger for Altera Quartus II and Icarus Verilog. "
    "Given the specification, buggy RTL, and simulator/linter error log, fix all syntax, lint, "
    "and functional bugs. Return ONLY the corrected single IEEE 1364-2001 Verilog module."
)

SYSTEM_PLANNER = (
    "Convert the hardware design request into a strict JSON design contract specifying "
    "module_name, ports, clock, reset, and verification vectors. Return ONLY valid JSON."
)


def norm_code(code: str) -> str:
    code = re.sub(r"//.*", "", code or "")
    code = re.sub(r"/\*.*?\*/", "", code, flags=re.S)
    return re.sub(r"\s+", " ", code).strip()


def code_hash(code: str) -> str:
    return hashlib.sha256(norm_code(code).encode("utf-8")).hexdigest()


def norm_text(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip().lower())


def load_jsonl(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    rows = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def extract_module_name(rtl: str) -> str:
    m = re.search(r"\bmodule\s+([A-Za-z_][A-Za-z0-9_]*)\b", rtl or "")
    return m.group(1) if m else "top_module"


def strip_verified_prefix(prompt: str, rtl: str) -> tuple[str, str, bool]:
    """Chuan hoa ten module RTLLM: go tien to `verified_` (VD: `verified_pulse_detector` -> `pulse_detector`)."""
    m = re.search(r"\bmodule\s+(verified_([A-Za-z][A-Za-z0-9_]*))\b", rtl or "")
    if not m:
        return prompt, rtl, False
    old_name, new_name = m.group(1), m.group(2)
    rtl_clean = re.sub(r"\bmodule\s+" + re.escape(old_name) + r"\b", f"module {new_name}", rtl, count=1)
    prompt_clean = re.sub(r"\b" + re.escape(old_name) + r"\b", new_name, prompt)
    return prompt_clean, rtl_clean, True


def make_sft_record(prompt: str, rtl: str, meta: dict, system: str = SYSTEM_RTL) -> dict:
    return {
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt.strip()},
            {"role": "assistant", "content": rtl.strip()},
        ],
        "meta": meta,
    }


def make_rag_prompt(prompt: str, ref_rtl: str) -> str:
    # An danh ten module mau de tranh LLM copy nham ten
    ref_clean = re.sub(
        r"\bmodule\s+([A-Za-z_][A-Za-z0-9_]*)\b",
        "module ref_example_1",
        ref_rtl.strip(),
        count=1,
    )
    return (
        f"Reference Verilog-2001 example (for style & syntax only; do NOT copy its module name):\n"
        f"{ref_clean}\n\n"
        f"Task Specification:\n{prompt.strip()}"
    )


def build_datasets(root: Path, out_dir: Path, seed: int = 2026) -> dict:
    rng = random.Random(seed)
    data_dir = root / "training" / "data"
    kb_path = root / "knowledge_base" / "hardware_db.json"
    bench_dir = root / "benchmarks"

    # ------------------------------------------------------------------
    # 1. Dong bang bo Benchmark giu rieng (Zero-Leakage reference)
    # ------------------------------------------------------------------
    benchmark_items: list[dict] = []
    blocked_hashes: set[str] = set()
    blocked_specs: set[str] = set()
    blocked_names: set[str] = set()

    # 1a. Teacher-distilled val (25 mach giu rieng)
    distill_val = load_jsonl(data_dir / "teacher_distilled_val.jsonl")
    for idx, r in enumerate(distill_val):
        rtl = r.get("rtl", "").strip()
        prompt = r.get("prompt", "").strip()
        if not rtl or not prompt:
            continue
        top = r.get("top") or extract_module_name(rtl)
        blocked_hashes.add(code_hash(rtl))
        blocked_specs.add(norm_text(prompt))
        blocked_names.add(top.lower())
        benchmark_items.append({
            "id": r.get("id") or f"distill_val_{idx}",
            "group": "distilled_val",
            "top": top,
            "prompt": prompt,
            "reference_rtl": rtl,
            "width": r.get("width"),
            "mode": r.get("mode", "unknown"),
        })

    # 1b. Parametric held-out widths (7, 13, 23, 40 bit) — lay phan tang 40 bai
    param_test = load_jsonl(data_dir / "test.jsonl")
    for r in param_test:
        if r.get("rtl"):
            blocked_hashes.add(code_hash(r["rtl"]))
        if r.get("prompt"):
            blocked_specs.add(norm_text(r["prompt"]))

    rng_bench = random.Random(seed + 1)
    by_fam_mode: dict[tuple, list[dict]] = {}
    for r in param_test:
        by_fam_mode.setdefault((r.get("family"), r.get("mode")), []).append(r)
    keys = sorted(by_fam_mode.keys())
    rng_bench.shuffle(keys)
    for k in keys[:40]:
        r = rng_bench.choice(by_fam_mode[k])
        benchmark_items.append({
            "id": r.get("top") or f"param_{k[0]}_{k[1]}",
            "group": "parametric_heldout",
            "top": r.get("top") or extract_module_name(r["rtl"]),
            "prompt": r["prompt"],
            "reference_rtl": r["rtl"],
            "width": r.get("width"),
            "mode": r.get("mode"),
            "family": r.get("family"),
        })

    # 1c. Benchmarks thu muc benchmarks/ (VerilogEval / RTLLM / VeriPrefer)
    if bench_dir.is_dir():
        for sub in ("verilog_eval", "rtllm", "veriprefer"):
            sub_dir = bench_dir / sub
            if not sub_dir.is_dir():
                continue
            for md_file in sorted(sub_dir.glob("*.md")):
                text = md_file.read_text(encoding="utf-8", errors="ignore").strip()
                if not text:
                    continue
                blocked_specs.add(norm_text(text))
                blocked_names.add(md_file.stem.lower())
                benchmark_items.append({
                    "id": f"bench_{sub}_{md_file.stem}",
                    "group": f"benchmark_{sub}",
                    "top": md_file.stem,
                    "prompt": text,
                    "reference_rtl": "",
                    "mode": "unknown",
                })

    write_jsonl(out_dir / "benchmark_heldout.jsonl", benchmark_items)

    # ------------------------------------------------------------------
    # 2. Thu thap & loc ro ri cho SFT Stage 1 (Easy) va Stage 2 (Hard)
    # ------------------------------------------------------------------
    seen_train_hashes: set[str] = set()
    stage1_raw: list[dict] = []
    stage2_raw: list[dict] = []
    stripped_verified_count = 0

    def try_add(prompt: str, rtl: str, meta: dict, bucket: list[dict], max_rtl_chars: int = 3200) -> bool:
        nonlocal stripped_verified_count
        prompt = (prompt or "").strip()
        rtl = (rtl or "").strip()
        if not prompt or not rtl or len(rtl) > max_rtl_chars:
            return False
        if "module " not in rtl or "endmodule" not in rtl:
            return False
        prompt, rtl, was_stripped = strip_verified_prefix(prompt, rtl)
        h = code_hash(rtl)
        if h in blocked_hashes or h in seen_train_hashes:
            return False
        if norm_text(prompt) in blocked_specs:
            return False
        top = extract_module_name(rtl).lower()
        if top in blocked_names and meta.get("source") != "parametric":
            return False
        if was_stripped:
            stripped_verified_count += 1
        seen_train_hashes.add(h)
        bucket.append({"prompt": prompt, "rtl": rtl, "meta": meta})
        return True

    # 2a. Parametric train.jsonl (lay phan tang toi da 4 width/nhom de can bang, khong bi ap dao)
    param_train = load_jsonl(data_dir / "train.jsonl")
    rng.shuffle(param_train)
    param_counts: dict[tuple, int] = {}
    for r in param_train:
        key = (r.get("family"), r.get("mode"))
        if param_counts.get(key, 0) >= 4:
            continue
        meta = {"source": "parametric", "family": r.get("family"), "mode": r.get("mode"), "width": r.get("width")}
        if try_add(r.get("prompt", ""), r.get("rtl", ""), meta, stage1_raw):
            param_counts[key] = param_counts.get(key, 0) + 1

    # 2b. Clean-1000 LoRA subset (tieng Viet phan tang)
    for r in load_jsonl(data_dir / "clean_1000_lora.jsonl"):
        mode = r.get("mode", "comb")
        target_bucket = stage1_raw if mode == "comb" else stage2_raw
        try_add(
            r.get("prompt", ""),
            r.get("rtl", ""),
            {"source": "clean_1000", "family": r.get("family"), "mode": mode},
            target_bucket,
        )

    # 2c. Teacher-Distilled train (giao trinh FPGA tieng Viet + VerilogDB)
    for r in load_jsonl(data_dir / "teacher_distilled_train.jsonl"):
        try_add(
            r.get("prompt", ""),
            r.get("rtl", ""),
            {"source": "teacher_distilled", "id": r.get("id"), "mode": r.get("mode", "seq")},
            stage2_raw,
        )

    # 2d. hardware_db.json (3.711 mau sach song ngu)
    if kb_path.is_file():
        kb_entries = json.loads(kb_path.read_text(encoding="utf-8"))
        rng.shuffle(kb_entries)
        hard_cats = {"Control / FSM", "Memory / FIFO", "Communication / Protocol", "Clock & Timing"}
        for e in kb_entries:
            rtl = e.get("golden_rtl") or ""
            # Uu tien spec_vi (70%) va spec tieng Anh (30%) de giu nang luc song ngu
            spec_vi = (e.get("spec_vi") or "").strip()
            spec_en = (e.get("spec") or "").strip()
            if spec_vi and spec_en:
                prompt = spec_vi if rng.random() < 0.72 else spec_en
            else:
                prompt = spec_vi or spec_en
            cat = e.get("category") or "Other"
            is_hard = (cat in hard_cats) or bool(e.get("is_sequential")) or len(rtl) > 700
            meta = {
                "source": e.get("source", "hardware_db"),
                "category": cat,
                "is_sequential": bool(e.get("is_sequential")),
                "id": e.get("id"),
            }
            try_add(prompt, rtl, meta, stage2_raw if is_hard else stage1_raw)

    # ------------------------------------------------------------------
    # 3. Tang cuong RAG-augmented (~30% cho Stage 2) de model dung tot RAG
    # ------------------------------------------------------------------
    sft_stage1 = [make_sft_record(x["prompt"], x["rtl"], x["meta"]) for x in stage1_raw]
    sft_stage2: list[dict] = []
    for idx, x in enumerate(stage2_raw):
        sft_stage2.append(make_sft_record(x["prompt"], x["rtl"], x["meta"]))
        if idx % 3 == 0 and len(stage2_raw) > 5:
            # Lay 1 mau khac cung nhom (hoac ngau nhien) lam reference style
            ref = stage2_raw[(idx + 7) % len(stage2_raw)]
            if len(ref["rtl"]) <= 1400:
                rag_p = make_rag_prompt(x["prompt"], ref["rtl"])
                rag_meta = dict(x["meta"], rag_augmented=True)
                sft_stage2.append(make_sft_record(rag_p, x["rtl"], rag_meta))

    # Tach ~120 mau lam val_rtl de theo doi eval loss khi train SFT
    sft_all = sft_stage1 + sft_stage2
    rng.shuffle(sft_all)
    val_size = min(150, max(40, len(sft_all) // 25))
    val_rtl = sft_all[:val_size]
    sft_train_all = sft_all[val_size:]

    rng.shuffle(sft_stage1)
    rng.shuffle(sft_stage2)
    write_jsonl(out_dir / "sft_stage1_easy.jsonl", sft_stage1)
    write_jsonl(out_dir / "sft_stage2_hard.jsonl", sft_stage2)
    write_jsonl(out_dir / "sft_all.jsonl", sft_train_all)
    write_jsonl(out_dir / "val_rtl.jsonl", val_rtl)

    # ------------------------------------------------------------------
    # 4. Tap Repair (KB3) tu preference_repairs.jsonl
    # ------------------------------------------------------------------
    repair_records: list[dict] = []
    for r in load_jsonl(data_dir / "preference_repairs.jsonl"):
        spec = r.get("prompt") or r.get("spec") or ""
        buggy = r.get("rejected") or r.get("buggy_rtl") or ""
        fixed = r.get("chosen") or r.get("fixed_rtl") or ""
        err = r.get("error") or r.get("feedback") or "Simulation/Lint failure."
        if spec and buggy and fixed:
            user_msg = (
                f"Specification:\n{spec.strip()}\n\n"
                f"Buggy RTL:\n{buggy.strip()}\n\n"
                f"EDA Error / Feedback:\n{str(err).strip()}\n\n"
                f"Fix the RTL and return only the corrected Verilog-2001 module."
            )
            repair_records.append(make_sft_record(user_msg, fixed, {"source": "preference_repairs"}, SYSTEM_REPAIR))
    write_jsonl(out_dir / "sft_repair.jsonl", repair_records)

    # ------------------------------------------------------------------
    # 5. Tap Planner JSON (KB3) tu model_runs/ (neu ton tai)
    # ------------------------------------------------------------------
    planner_records: list[dict] = []
    runs_dir = root / "model_runs"
    if runs_dir.is_dir():
        seen_req: set[str] = set()
        for run_sub in sorted(runs_dir.glob("design-*")):
            req_f = run_sub / "request.txt"
            con_f = run_sub / "contract.json"
            sum_f = run_sub / "summary.json"
            if not (req_f.is_file() and con_f.is_file()):
                continue
            if sum_f.is_file():
                try:
                    summ = json.loads(sum_f.read_text(encoding="utf-8"))
                    if not summ.get("passed", True):
                        continue
                except Exception:
                    pass
            req_text = req_f.read_text(encoding="utf-8", errors="ignore").strip()
            if not req_text or norm_text(req_text) in seen_req:
                continue
            seen_req.add(norm_text(req_text))
            con_text = con_f.read_text(encoding="utf-8", errors="ignore").strip()
            planner_records.append(
                make_sft_record(req_text, con_text, {"source": "model_runs", "run": run_sub.name}, SYSTEM_PLANNER)
            )
    write_jsonl(out_dir / "sft_planner.jsonl", planner_records)

    # ------------------------------------------------------------------
    # 6. Tap prompt cho ORPO Rejection Sampling (KB4) & GRPO (KB5)
    # ------------------------------------------------------------------
    pool = [
        {"prompt": x["prompt"], "reference_rtl": x["rtl"], "top": extract_module_name(x["rtl"]), "meta": x["meta"]}
        for x in (stage2_raw + stage1_raw[:400])
        if len(x["rtl"]) <= 1800
    ]
    rng.shuffle(pool)
    write_jsonl(out_dir / "orpo_prompts.jsonl", pool[:1200])
    write_jsonl(out_dir / "grpo_prompts.jsonl", pool[:800])

    summary = {
        "benchmark_heldout": len(benchmark_items),
        "sft_stage1_easy": len(sft_stage1),
        "sft_stage2_hard": len(sft_stage2),
        "sft_all_train": len(sft_train_all),
        "val_rtl": len(val_rtl),
        "sft_repair": len(repair_records),
        "sft_planner": len(planner_records),
        "orpo_prompts": min(len(pool), 1200),
        "grpo_prompts": min(len(pool), 800),
        "blocked_leakage_hashes": len(blocked_hashes),
        "stripped_verified_prefix": stripped_verified_count,
    }
    (out_dir / "dataset_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    return summary


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "prepared")
    ap.add_argument("--seed", type=int, default=2026)
    args = ap.parse_args()
    summary = build_datasets(args.root, args.out, args.seed)
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

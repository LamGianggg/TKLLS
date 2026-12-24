#!/usr/bin/env python3
"""07_bench_vllm_bestofn.py — Report 2: Do TOC DO vLLM + DO CHINH XAC Best-of-N + kb3_lora_repair tren 10 mach chuan.

So sanh truc tiep voi Report 1 (`06_bench_speed_accuracy.py`) tren cung bo 10 mach Cap 1 -> Cap 3.
Yeu cau: `bash lab_training/serve_lab_vllm.sh` dang chay tai http://127.0.0.1:8080.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time
from urllib.request import ProxyHandler, Request, build_opener

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

# Tai su dung dung bo 10 mach + testbench cua Report 1 de so sanh cong bang 1:1
import importlib.util

_spec = importlib.util.spec_from_file_location("bench06", HERE / "06_bench_speed_accuracy.py")
_b06 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_b06)
SUITE = _b06.SUITE
SYSTEM_RTL = _b06.SYSTEM_RTL
SYSTEM_REPAIR = _b06.SYSTEM_REPAIR
run_tb = _b06.run_tb
extract_verilog = _b06.extract_verilog


def post_chat(client, url: str, model: str, system: str, user: str, n: int, temp: float, max_tokens: int = 900) -> tuple[list[str], int, float]:
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "n": n,
        "temperature": temp,
        "top_p": 0.92 if temp > 0 else 1.0,
        "max_tokens": max_tokens,
    }
    req = Request(url + "/v1/chat/completions", json.dumps(payload).encode("utf-8"), {"Content-Type": "application/json"})
    t0 = time.perf_counter()
    with client.open(req, timeout=300) as resp:
        data = json.load(resp)
    dt = max(1e-4, time.perf_counter() - t0)
    texts = [c["message"]["content"].strip() for c in data["choices"]]
    comp_toks = int((data.get("usage") or {}).get("completion_tokens", 0))
    return texts, comp_toks, dt


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", type=str, default="http://127.0.0.1:18080")
    ap.add_argument("--rtl-model", type=str, default="rtl")
    ap.add_argument("--repair-model", type=str, default="repair")
    ap.add_argument("--best-of-n", type=int, default=4, help="So ung vien sinh song song o luot 1 (1 greedy + N-1 sampled)")
    ap.add_argument("--max-repairs", type=int, default=2)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    client = build_opener(ProxyHandler({}))
    # Warmup 1 request nho de CUDA Graph on dinh truoc khi bam gio
    print(f"=== Benchmarking vLLM at {args.url} | rtl={args.rtl_model} | repair={args.repair_model} | Best-of-{args.best_of_n} ===", flush=True)
    post_chat(client, args.url, args.rtl_model, SYSTEM_RTL, "Write module w(input a, output y); assign y=a; endmodule", n=1, temp=0.0, max_tokens=32)

    print("\n| Circuit | Tier | Pass@1 | BestOfN | Final | LLM(s) | TotalTok | Speed(tok/s) | Note |")
    print("| :--- | :--- | :---: | :---: | :---: | ---: | ---: | ---: | :--- |")

    p1_cnt = 0
    bon_cnt = 0
    fin_cnt = 0
    total_toks = 0
    total_llm_s = 0.0
    records = []

    for item in SUITE:
        # 1. Greedy Pass@1 (temp=0.0)
        texts1, toks1, dt1 = post_chat(client, args.url, args.rtl_model, SYSTEM_RTL, item["prompt"], n=1, temp=0.0)
        rtl1, _ = extract_verilog(texts1[0])
        _, _, ok1, log1 = run_tb(rtl1, item["tb"])

        item_toks = toks1
        item_dt = dt1
        p1 = ok1
        bon = ok1
        fin = ok1
        best_rtl = rtl1
        best_log = log1

        # 2. Neu greedy chua PASS va best_of_n > 1 -> sinh song song (N-1) ung vien trong 1 batch vLLM!
        if (not fin) and args.best_of_n > 1:
            texts_n, toks_n, dt_n = post_chat(
                client, args.url, args.rtl_model, SYSTEM_RTL, item["prompt"],
                n=args.best_of_n - 1, temp=0.55,
            )
            item_toks += toks_n
            item_dt += dt_n
            for raw_c in texts_n:
                rtl_c, _ = extract_verilog(raw_c)
                c_ok, l_ok, s_ok, log_c = run_tb(rtl_c, item["tb"])
                if s_ok:
                    bon = True
                    fin = True
                    best_rtl = rtl_c
                    best_log = "SPEC2RTL_PASS"
                    break
                elif c_ok and l_ok and ("iverilog:" in best_log):
                    best_rtl = rtl_c
                    best_log = log_c

        # 3. Neu Best-of-N van chua PASS -> vong sua loi song song (n=2) voi `repair` LoRA
        for rep_i in range(1, args.max_repairs + 1):
            if fin:
                break
            rep_prompt = (
                f"Specification:\n{item['prompt']}\n\n"
                f"Buggy RTL:\n{best_rtl}\n\n"
                f"EDA Simulation / Lint Error:\n{best_log}\n\n"
                f"Carefully check off-by-one shift/bit-order/NBA update bugs. "
                f"Fix ALL bugs and return ONLY the corrected IEEE 1364-2001 Verilog module."
            )
            texts_r, toks_r, dt_r = post_chat(
                client, args.url, args.repair_model, SYSTEM_REPAIR, rep_prompt,
                n=2, temp=0.25 * rep_i,
            )
            item_toks += toks_r
            item_dt += dt_r
            for raw_r in texts_r:
                rtl_r, _ = extract_verilog(raw_r)
                _, _, s_ok, log_r = run_tb(rtl_r, item["tb"])
                if s_ok:
                    fin = True
                    best_rtl = rtl_r
                    best_log = "SPEC2RTL_PASS"
                    break
                else:
                    best_rtl = rtl_r
                    best_log = log_r

        p1_cnt += int(p1)
        bon_cnt += int(bon)
        fin_cnt += int(fin)
        total_toks += item_toks
        total_llm_s += item_dt
        tps = item_toks / max(1e-4, item_dt)
        note = "PASS" if fin else best_log[:58]
        print(
            f"| {item['id']} | {item['tier']} | {'PASS' if p1 else 'FAIL'} | {'PASS' if bon else 'FAIL'} | "
            f"{'PASS' if fin else 'FAIL'} | {item_dt:.2f} | {item_toks} | {tps:.1f} | {note} |",
            flush=True,
        )
        records.append({
            "id": item["id"], "tier": item["tier"], "pass_at_1": p1, "best_of_n": bon,
            "final_pass": fin, "llm_sec": round(item_dt, 2), "tokens": item_toks,
            "tok_per_sec": round(tps, 2), "last_log": best_log, "final_rtl": best_rtl,
        })

    summary = {
        "backend": "vLLM",
        "best_of_n": args.best_of_n,
        "pass_at_1": f"{p1_cnt}/{len(SUITE)} ({100.0 * p1_cnt / len(SUITE):.1f}%)",
        "best_of_n_pass": f"{bon_cnt}/{len(SUITE)} ({100.0 * bon_cnt / len(SUITE):.1f}%)",
        "final_pass": f"{fin_cnt}/{len(SUITE)} ({100.0 * fin_cnt / len(SUITE):.1f}%)",
        "avg_llm_sec_per_circuit": round(total_llm_s / len(SUITE), 2),
        "throughput_tok_per_sec": round(total_toks / max(1e-4, total_llm_s), 2),
        "records": records,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(
        f"\n=== REPORT 2 (vLLM): Pass@1={summary['pass_at_1']} | BestOf{args.best_of_n}={summary['best_of_n_pass']} | "
        f"Final={summary['final_pass']} | AvgTime={summary['avg_llm_sec_per_circuit']}s/circuit | "
        f"Throughput={summary['throughput_tok_per_sec']} tok/s ==="
    )


if __name__ == "__main__":
    main()

#!/usr/bin/env bash
# run_eval_pack.sh — Goi 4: Chay bo danh gia chuan 76 mach held-out (Ablation),
# benchmark vLLM 10 mach (port 18080), 15 mach E2E, va tuy chon GRPO/RLVR tren GPU Lab.
# Luu y: Chay o Tab SSH thu 2 (hoac tmux new -s bench) — KHONG chay de len phien vLLM!
set -euo pipefail

ROOT="${VLGDB_ROOT:-$HOME/vlgdb}"
MODEL="${BASE_MODEL:-Qwen/Qwen2.5-Coder-14B-Instruct}"
VLLM_URL="${VLLM_URL:-http://127.0.0.1:18080}"
RUN_GRPO="${1:-}"

cd "$ROOT"
source "$ROOT/activate_rtl.sh"
mkdir -p "$ROOT/outputs/eval_pack"

echo "=== [1/3] Ablation 76 mach held-out: Base vs KB1 vs KB4 ==="
python lab_training/05_eval_and_export.py \
  --model "$MODEL" \
  --benchmark "$ROOT/lab_training/prepared/benchmark_heldout.jsonl" \
  --adapters \
    base=NONE \
    kb1="$ROOT/outputs/kb1_best_ep2" \
    kb4="$ROOT/outputs/kb4_orpo/adapter" \
  --out "$ROOT/outputs/eval_pack/ablation_76_heldout.json"

echo "=== [2/3] Benchmark vLLM Best-of-N (10 mach Cap 1 -> Cap 3) ==="
if curl -sf "$VLLM_URL/health" >/dev/null 2>&1; then
  python lab_training/07_bench_vllm_bestofn.py \
    --url "$VLLM_URL" --rtl-model rtl --repair-model repair \
    --best-of-n 4 \
    --out "$ROOT/outputs/eval_pack/bench_vllm_10circuits.json"
  echo "=== [3/3] Benchmark 15 mach E2E qua vLLM ==="
  python agent/benchmark_suite_15.py \
    --mode live --backend remote_vllm --remote-url "$VLLM_URL" \
    --out-json "$ROOT/outputs/eval_pack/bench_vllm_15circuits.json"
else
  echo "[SKIP] vLLM chua bat tai $VLLM_URL — bo qua buoc [2/3] va [3/3]."
fi

if [[ "$RUN_GRPO" == "--grpo" ]]; then
  echo "=== [OPTIONAL] Huan luyen GRPO / RLVR voi thuong tu iverilog ==="
  python lab_training/04_train_grpo_rlvr.py \
    --model "$MODEL" \
    --adapter "$ROOT/outputs/kb4_orpo/adapter" \
    --prompts "$ROOT/lab_training/prepared/grpo_prompts.jsonl" \
    --out "$ROOT/outputs/kb5_grpo" \
    --num-generations 4 --max-steps 200
fi

echo "=== HOAN TAT! Ket qua luu tai $ROOT/outputs/eval_pack/ ==="
ls -lh "$ROOT/outputs/eval_pack/"

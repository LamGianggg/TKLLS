#!/usr/bin/env bash
# ==============================================================================
# serve_lab_vllm.sh — Chay vLLM 0.31+ (CUDA Graphs + Multi-LoRA) tren GPU Lab (48GB)
# Ho tro dong thoi 3 model name qua OpenAI API (/v1/chat/completions):
#   - "Qwen/Qwen2.5-Coder-14B-Instruct" : Base 14B (lap JSON Contract)
#   - "rtl"                             : 14B + kb4_orpo (sinh RTL Verilog-2001)
#   - "repair"                          : 14B + kb3_lora_repair (sua loi EDA)
# Luu y: Server can CUDA 12.8+ cho FlashInfer sampler; mac dinh tat FlashInfer sampler
# va dung --quantization fp8 --gpu-memory-utilization 0.55 de chay an toan khi GPU chia se.
# ==============================================================================
set -euo pipefail

export WORK_ROOT="${WORK_ROOT:-$HOME/vlgdb}"
export CUDA_VISIBLE_DEVICES="${CUDA_VISIBLE_DEVICES:-2}"
export BASE_MODEL="${BASE_MODEL:-Qwen/Qwen2.5-Coder-14B-Instruct}"
export PORT="${PORT:-18080}"
export GPU_UTIL="${GPU_UTIL:-0.55}"
export QUANT="${QUANT:-fp8}"
export VLLM_USE_FLASHINFER_SAMPLER="${VLLM_USE_FLASHINFER_SAMPLER:-0}"
export LD_LIBRARY_PATH="/home/research01/vlgdb/.mamba/envs/rtl14b/lib:${LD_LIBRARY_PATH:-}"

RTL_ADAPTER="${RTL_ADAPTER:-$WORK_ROOT/outputs/kb4_orpo/adapter}"
REPAIR_ADAPTER="${REPAIR_ADAPTER:-$WORK_ROOT/outputs/kb3_lora_repair/adapter}"

LORA_ARGS=()
if [ -d "$RTL_ADAPTER" ]; then
    LORA_ARGS+=("rtl=$RTL_ADAPTER")
fi
if [ -d "$REPAIR_ADAPTER" ]; then
    LORA_ARGS+=("repair=$REPAIR_ADAPTER")
fi

echo "=== Starting vLLM on GPU=$CUDA_VISIBLE_DEVICES | Port=$PORT | Quant=$QUANT | Util=$GPU_UTIL ==="
echo "  Base  : $BASE_MODEL"
echo "  LoRAs : ${LORA_ARGS[*]:-NONE}"

CMD=(
    vllm serve "$BASE_MODEL"
    --host 127.0.0.1
    --port "$PORT"
    --dtype bfloat16
    --max-model-len 6144
    --gpu-memory-utilization "$GPU_UTIL"
    --enable-prefix-caching
)

if [ -n "$QUANT" ] && [ "$QUANT" != "none" ]; then
    CMD+=(--quantization "$QUANT")
fi

if [ "${#LORA_ARGS[@]}" -gt 0 ]; then
    CMD+=(--enable-lora --max-lora-rank 32 --max-loras 2 --lora-modules "${LORA_ARGS[@]}")
fi

exec "${CMD[@]}"

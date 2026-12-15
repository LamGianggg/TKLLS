#!/usr/bin/env bash
# ==============================================================================
# export_gguf.sh — Chuyen PEFT LoRA Adapter sang dinh dang GGUF de tai ve WinSCP
# Cach dung:
#   bash lab_training/export_gguf.sh <HF_BASE_MODEL> <PEFT_ADAPTER_DIR> <OUT_GGUF_PATH>
# ==============================================================================
set -euo pipefail

if [ "$#" -lt 3 ]; then
    echo "Usage: $0 <HF_BASE_MODEL_OR_LOCAL_DIR> <PEFT_ADAPTER_DIR> <OUT_GGUF_PATH>"
    exit 1
fi

BASE_MODEL="$1"
ADAPTER_DIR="$2"
OUT_GGUF="$3"
WORK_ROOT="${WORK_ROOT:-$HOME/vlgdb}"
CONVERTER="$WORK_ROOT/llama.cpp/convert_lora_to_gguf.py"

if [ ! -f "$CONVERTER" ]; then
    echo "[ERROR] Khong tim thay $CONVERTER. Hay chay 00_setup_lab.sh truoc."
    exit 1
fi

mkdir -p "$(dirname "$OUT_GGUF")"

echo "=== Converting PEFT LoRA -> GGUF (F16) ==="
echo "  Base   : $BASE_MODEL"
echo "  Adapter: $ADAPTER_DIR"
echo "  Output : $OUT_GGUF"

python "$CONVERTER" \
    --base-model-id "$BASE_MODEL" \
    --outtype f16 \
    --outfile "$OUT_GGUF" \
    "$ADAPTER_DIR"

ls -lh "$OUT_GGUF"
echo "=== [DONE] Dung WinSCP tai file $OUT_GGUF ve D:\\verilogDB\\TKLLS\\training\\artifacts\\ ==="

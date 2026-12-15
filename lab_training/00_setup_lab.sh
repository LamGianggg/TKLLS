#!/usr/bin/env bash
# ==============================================================================
# 00_setup_lab.sh — Setup moi truong Fine-Tuning 12B-14B tren bcseserver1
# - Khong can sudo (dung micromamba cai Python 3.10 + iverilog + toolchain)
# - Mac dinh khoa GPU 2 (RTX 6000 Ada 48GB dang trong; tranh GPU 0 & 1 cua vLLM)
# - Dat toan bo cache HuggingFace/Pip/Torch trong ~/vlgdb/.cache (o NVMe 743GB)
# ==============================================================================
set -euo pipefail

export WORK_ROOT="${WORK_ROOT:-$HOME/vlgdb}"
export MAMBA_ROOT_PREFIX="$WORK_ROOT/.mamba"
export ENV_NAME="rtl14b"
export CUDA_VISIBLE_DEVICES="${CUDA_VISIBLE_DEVICES:-2}"

export HF_HOME="$WORK_ROOT/.cache/huggingface"
export TORCH_HOME="$WORK_ROOT/.cache/torch"
export PIP_CACHE_DIR="$WORK_ROOT/.cache/pip"
export TMPDIR="$WORK_ROOT/.cache/tmp"
mkdir -p "$HF_HOME" "$TORCH_HOME" "$PIP_CACHE_DIR" "$TMPDIR" "$WORK_ROOT/outputs"

echo "=== [1/5] Kiem tra GPU dich (CUDA_VISIBLE_DEVICES=$CUDA_VISIBLE_DEVICES) ==="
nvidia-smi -i "$CUDA_VISIBLE_DEVICES" --query-gpu=index,name,memory.used,memory.total --format=csv

echo "=== [2/5] Cai dat micromamba (khong can sudo) ==="
BIN_DIR="$WORK_ROOT/.local/bin"
mkdir -p "$BIN_DIR"
export PATH="$BIN_DIR:$PATH"

if [ ! -x "$BIN_DIR/micromamba" ]; then
    curl -Ls https://micro.mamba.pm/api/micromamba/linux-64/latest | tar -xvj -C "$BIN_DIR" --strip-components=1 bin/micromamba
fi

if [ ! -d "$MAMBA_ROOT_PREFIX/envs/$ENV_NAME" ]; then
    "$BIN_DIR/micromamba" create -y -n "$ENV_NAME" -c conda-forge \
        python=3.10 iverilog pip git cmake ninja pkg-config
fi

eval "$("$BIN_DIR/micromamba" shell hook --shell bash)"
micromamba activate "$ENV_NAME"

echo "Python: $(which python) ($(python --version))"
echo "Icarus: $(which iverilog) ($(iverilog -V | head -n 1))"

echo "=== [3/5] Cai dat PyTorch CUDA 12.4 + thu vien Fine-Tuning ==="
pip install --upgrade pip wheel setuptools
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu124
pip install \
    "transformers>=4.49.0" \
    "peft>=0.14.0" \
    "trl>=0.15.0" \
    "accelerate>=1.3.0" \
    "bitsandbytes>=0.45.0" \
    "datasets>=3.2.0" \
    "sentencepiece" \
    "protobuf" \
    "gguf>=0.14.0" \
    "numpy" \
    "tqdm" \
    "huggingface_hub[cli]"

# Tuy chon tang toc (Unsloth + vLLM). Neu fail wheel khong lam dung script.
echo "=== [4/5] Cai dat Unsloth & vLLM (tuy chon tang toc SFT/GRPO/Rejection Sampling) ==="
pip install --no-deps unsloth || echo "[WARN] Bo qua unsloth, cac script van chay bang PEFT+TRL chuan."
pip install vllm || echo "[WARN] Bo qua vllm, Rejection Sampling se fallback sang HF generate."

echo "=== [5/5] Clone llama.cpp (phuc vu convert_lora_to_gguf.py) ==="
if [ ! -d "$WORK_ROOT/llama.cpp" ]; then
    git clone --depth 1 https://github.com/ggerganov/llama.cpp.git "$WORK_ROOT/llama.cpp"
fi

# Tao file kich hoat nhanh moi khi vao tmux
cat > "$WORK_ROOT/activate_rtl.sh" << EOF
export WORK_ROOT="$WORK_ROOT"
export MAMBA_ROOT_PREFIX="$MAMBA_ROOT_PREFIX"
export PATH="$BIN_DIR:\$PATH"
export CUDA_VISIBLE_DEVICES="\${CUDA_VISIBLE_DEVICES:-2}"
export HF_HOME="$HF_HOME"
export TORCH_HOME="$TORCH_HOME"
export PIP_CACHE_DIR="$PIP_CACHE_DIR"
export TMPDIR="$TMPDIR"
export PYTORCH_CUDA_ALLOC_CONF="expandable_segments:True"
eval "\$("$BIN_DIR/micromamba" shell hook --shell bash)"
micromamba activate "$ENV_NAME"
echo "[OK] Env=$ENV_NAME | GPU=\$CUDA_VISIBLE_DEVICES | iverilog=\$(which iverilog)"
EOF
chmod +x "$WORK_ROOT/activate_rtl.sh"

python -c "
import torch, transformers, peft, trl
print('Torch:', torch.__version__, '| CUDA available:', torch.cuda.is_available())
if torch.cuda.is_available():
    print('Active GPU:', torch.cuda.get_device_name(0), '| VRAM GB:', round(torch.cuda.get_device_properties(0).total_memory/1e9, 2))
"
echo "=== HOAN TAT! Lan sau chi can: source ~/vlgdb/activate_rtl.sh ==="

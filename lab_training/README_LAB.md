# Hướng Dẫn Triển Khai Fine-Tuning 12B–14B Trên Server Lab (`bcseserver1`)

Cấu hình đích: **GPU 2 — NVIDIA RTX 6000 Ada (48 GB VRAM)**, ổ NVMe trống **743 GB**, đường dẫn `~/vlgdb`.
> **QUAN TRỌNG**: GPU 0 và GPU 1 đang chạy `vLLM` của nhóm khác (~45,8 GB/GPU). Toàn bộ script đã khóa mặc định `CUDA_VISIBLE_DEVICES=2`.

---

## Bước 1: Upload Bằng WinSCP (chỉ ~20 MB)
Mở WinSCP kết nối `research01@bcseserver1` → vào thư mục `/home/research01/vlgdb/` và kéo thả các mục sau từ `D:\verilogDB\TKLLS\`:
- `lab_training/`
- `knowledge_base/hardware_db.json` và `knowledge_base/reflection_db.json`
- `training/data/`
- `agent/` (ít nhất gồm `verilog_linter.py`, `model_flow.py`, `knowledge_matcher.py`, `design_contract.py`, `trained_examples.py`, `spec_analyzer.py`)
- `benchmarks/`

*(Không upload `model_runs/`, `quartus/`, `docs/`, `reports/`, `*.gguf`.)*

---

## Bước 2: Setup Môi Trường (Không Cần `sudo`)
Mở SSH và tạo phiên `tmux` để không bị ngắt khi mất mạng:

```bash
cd ~/vlgdb
sed -i 's/\r$//' lab_training/*.sh
chmod +x lab_training/*.sh

tmux new -s rtl_train
bash lab_training/00_setup_lab.sh
source ~/vlgdb/activate_rtl.sh
```

Nếu dùng **Gemma-3-12B-IT** (gated model trên HuggingFace), đăng nhập token 1 lần:
```bash
huggingface-cli login
```
*(Với `Qwen/Qwen2.5-Coder-14B-Instruct` không cần token.)*

---

## Bước 3: Chuẩn Hóa Dữ Liệu (Zero-Leakage)
Tạo tập SFT (Stage 1/2), Planner JSON, Repair và Benchmark giữ riêng (`lab_training/prepared/`):

```bash
python lab_training/01_prepare_datasets.py --root ~/vlgdb --out ~/vlgdb/lab_training/prepared
```

---

## Bước 4: Chạy Các Kịch Bản Fine-Tuning (Chọn Model Bằng `--model`)

Đặt biến model mặc định (`Qwen/Qwen2.5-Coder-14B-Instruct` hoặc `google/gemma-3-12b-it`):
```bash
export BASE_MODEL="Qwen/Qwen2.5-Coder-14B-Instruct"
```

### Kịch bản 1 — Baseline Full-Layer SFT (BF16 LoRA trên 48 GB VRAM)
```bash
python lab_training/02_train_sft.py \
  --model "$BASE_MODEL" \
  --scenario sft_bf16 \
  --precision bf16 \
  --rank 32 --epochs 3 \
  --data ~/vlgdb/lab_training/prepared/sft_all.jsonl \
  --val ~/vlgdb/lab_training/prepared/val_rtl.jsonl \
  --out ~/vlgdb/outputs/kb1_sft_bf16
```

### Kịch bản 2 — Curriculum 2-Stage SFT (Dễ → Khó)
```bash
# Pha 1: Mạch tổ hợp & tham số hóa độ rộng
python lab_training/02_train_sft.py \
  --model "$BASE_MODEL" \
  --scenario curriculum_s1 \
  --precision bf16 --rank 32 --epochs 2 --lr 1.5e-4 \
  --data ~/vlgdb/lab_training/prepared/sft_stage1_easy.jsonl \
  --out ~/vlgdb/outputs/kb2_stage1

# Pha 2: FSM, FIFO, UART/SPI + RAG-augmented (nối tiếp từ Pha 1)
python lab_training/02_train_sft.py \
  --model "$BASE_MODEL" \
  --resume-adapter ~/vlgdb/outputs/kb2_stage1/adapter \
  --scenario curriculum_s2 \
  --precision bf16 --rank 32 --epochs 2 --lr 6e-5 \
  --data ~/vlgdb/lab_training/prepared/sft_stage2_hard.jsonl \
  --out ~/vlgdb/outputs/kb2_curriculum_final
```

### Kịch bản 3 — Multi-Adapter Theo Vai Trò (`planner` / `repair`)
```bash
# Adapter chuyên sửa lỗi từ log iverilog + linter
python lab_training/02_train_sft.py \
  --model "$BASE_MODEL" \
  --scenario repair_adapter \
  --precision nf4 --rank 16 --epochs 3 \
  --data ~/vlgdb/lab_training/prepared/sft_repair.jsonl \
  --out ~/vlgdb/outputs/kb3_lora_repair
```

### Kịch bản 4 — EDA Rejection Sampling + ORPO (VeriPrefer)
```bash
# 1. Sinh cặp (chosen=PASS, rejected=FAIL) tự động bằng iverilog + verilog_linter
python lab_training/03_gen_pairs_and_orpo.py generate \
  --model "$BASE_MODEL" \
  --adapter ~/vlgdb/outputs/kb2_curriculum_final/adapter \
  --prompts ~/vlgdb/lab_training/prepared/orpo_prompts.jsonl \
  --out ~/vlgdb/lab_training/prepared/orpo_pairs.jsonl \
  --num-samples 4 --max-prompts 300

# 2. Huấn luyện ORPO (không cần reference model trong VRAM)
python lab_training/03_gen_pairs_and_orpo.py train-orpo \
  --model "$BASE_MODEL" \
  --adapter ~/vlgdb/outputs/kb2_curriculum_final/adapter \
  --pairs ~/vlgdb/lab_training/prepared/orpo_pairs.jsonl \
  --out ~/vlgdb/outputs/kb4_orpo
```

### Kịch bản 5 — Online GRPO / RLVR Với Phần Thưởng Từ `iverilog`
```bash
python lab_training/04_train_grpo_rlvr.py \
  --model "$BASE_MODEL" \
  --adapter ~/vlgdb/outputs/kb2_curriculum_final/adapter \
  --prompts ~/vlgdb/lab_training/prepared/grpo_prompts.jsonl \
  --out ~/vlgdb/outputs/kb5_grpo \
  --num-generations 4 --max-steps 200
```

---

## Bước 5: Đánh Giá So Sánh & Xuất GGUF Tải Về Qua WinSCP
```bash
# So sánh Base vs KB1 vs KB2 vs KB4 vs KB5 trên cùng bộ Benchmark giữ riêng
python lab_training/05_eval_and_export.py \
  --model "$BASE_MODEL" \
  --benchmark ~/vlgdb/lab_training/prepared/benchmark_heldout.jsonl \
  --adapters \
    base=NONE \
    kb1=~/vlgdb/outputs/kb1_sft_bf16/adapter \
    kb2=~/vlgdb/outputs/kb2_curriculum_final/adapter \
    kb4=~/vlgdb/outputs/kb4_orpo/adapter \
    kb5=~/vlgdb/outputs/kb5_grpo/adapter \
  --out ~/vlgdb/outputs/eval_comparison.json

# Convert adapter thắng cuộc sang GGUF (~150-300 MB) để tải về Windows qua WinSCP
bash lab_training/export_gguf.sh \
  "$BASE_MODEL" \
  ~/vlgdb/outputs/kb4_orpo/adapter \
  ~/vlgdb/outputs/gguf/rtl14b-orpo-lora.gguf
```

Sau khi xong, mở WinSCP tải file `~/vlgdb/outputs/gguf/*.gguf` và `eval_comparison.json` về máy Windows (`D:\verilogDB\TKLLS\training\artifacts\`).

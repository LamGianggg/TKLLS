# Phần 2 — Ablation Study chạy thật trên máy 16GB RAM (ổ D)

## Cách chạy đã thực hiện
Máy: RAM 15,8GB, GPU RTX 3050 8GB, ổ D trống ~187GB. Không dùng máy khác.
1. Chuyển LoRA adapter `models/qwen2.5_3b_verilog_dpo` (safetensors) → GGUF bằng `convert_lora_to_gguf.py` (llama.cpp b6000) + torch-CPU đặt tại `work/pylibs` trên ổ D → `models/qwen2.5_3b_verilog_dpo.gguf`.
2. Sinh code thật bằng `llama_cpp` với base `models/Qwen2.5-Coder-3B-Instruct.Q4_K_M.gguf` (1,8GB, vừa 16GB RAM):
   - A_base: base, không RAG
   - B_distilled: base+LoRA GGUF, không RAG
   - C_distilled_rag: base+LoRA + RAG (KnowledgeMatcher, backend lsa, đã decontaminate theo `run_ablation.build_filtered_kb`)
   - D_full: sinh như C; Reflection xử lý ở bước chấm
   - 10 task chọn lọc trong `benchmarks/ablation_eval_subset10.json`, temp=0.2, max_tokens=1024.
   - File sinh: `benchmarks/pregen_ablation_real/<config>/<task>.v` (đủ 40 file), script: `work/gen_ablation_pregen.py`.
3. Chấm bằng đúng `benchmarks/run_ablation.py --backend pregenerated --golden-tb-dir data/golden_tb --decontaminate` trên golden TB upstream.

## Kết quả (benchmarks/ablation_real_results.md)
| Cấu hình | Gen OK | Extraction | Lint sạch | Có TB chấm | Pass@1 | Final Pass |
|---|---:|---:|---:|---:|---:|---:|
| A_base | 10/10 | 9/10 (90%) | 9/9 | 9 | 1/9 (11,1%) | 1/9 (11,1%) |
| B_distilled | 10/10 | 1/10 (10%) | 1/1 | 1 | 1/1 | 1/1 |
| C_distilled_rag | 10/10 | 1/10 (10%) | 1/1 | 1 | 1/1 | 1/1 |
| D_full | 10/10 | 1/10 (10%) | 1/1 | 1 | 1/1 | 1/1 |

Pass/Final tính trên số task có TB chấm được (đã trích xuất code). Tính trên toàn bộ 10 task: mọi cấu hình đều 1/10 Final Pass.

## Diễn giải trung thực
- Base GGUF trích được code 9/10 nhưng chỉ 1/9 qua golden TB upstream (lệch cổng/tên module so với TB gốc là nguyên nhân chính).
- Adapter distilled 3B sinh văn phong Teacher-CoT dài và thoái hóa lặp, không tới được khối `module...endmodule` trong ngân sách 1024 token ở 9/10 task (kể cả khi thử 2048 token cho 1 task, xem `work/b_long_sample.txt`). RAG không cứu được extraction cho adapter này trên máy này.
- Đây là kết quả thực đo, không phải số bịa. Muốn B/C/D tốt hơn cần train lại adapter 3B với output ngắn gọn (code-first) hoặc tăng ngân sách sinh và dùng bản merge fp16 thay vì LoRA-on-Q4.

## Bằng chứng trên ổ D
- `benchmarks/ablation_real_results.json` + `.md`
- `benchmarks/pregen_ablation_real/` (40 file .v sinh thật) + `raw_log.json`
- `work/gen_ablation_pregen.py`, `work/gen_*.log`, `work/convert_lora.log`, `models/qwen2.5_3b_verilog_dpo.gguf`

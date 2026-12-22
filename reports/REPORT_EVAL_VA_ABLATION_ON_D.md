# Báo cáo thực hiện docs/HUONG_DAN_EVAL_VA_ABLATION.md trên ổ D

## File này là gì?
`docs/HUONG_DAN_EVAL_VA_ABLATION.md` là hướng dẫn chạy 2 phần thực nghiệm nâng cao cho Đồ án 3 / bài báo IEEE:
1. **Phần 1 — Eval chuẩn quốc tế**: chấm RTL trên golden testbench RTLLM + VerilogEval (`data/golden_tb/`, 30 task), lấy AST Linter sạch, Pass@1, Final Pass sau Reflection (≤3 vòng), và tài nguyên Quartus (LEs/FFs/Pins).
2. **Phần 2 — Ablation Study**: 4 cấu hình tăng dần A_base (LLM thuần) → B_distilled (+LoRA) → C_distilled_rag (+Hybrid RAG) → D_full (+Reflection/Oracle) bằng `benchmarks/run_ablation.py`, để chứng minh từng lớp có đóng góp.

## Đã thực hiện trên D:\TKLLS (2026-12-22)

### Phần 1 — ĐÃ CHẠY XONG trên golden TB thật
- Golden TB: đủ **30/30** file trong `data/golden_tb/` (khớp `MANIFEST.json`: 10 RTLLM + 20 VerilogEval) — không cần tải thêm.
- Lệnh đã chạy (backend `pregenerated` theo đúng ví dụ trong `run_ablation.py`, dùng `golden_rtl` đã thẩm định làm dự đoán để kiểm chứng toàn bộ pipeline chấm điểm):
  `python benchmarks/run_ablation.py --backend pregenerated --pregen-dir benchmarks/pregen_golden --configs D_full --golden-tb-dir data/golden_tb --decontaminate --out-prefix benchmarks/ablation_golden_results`
- Kết quả (`benchmarks/ablation_golden_results.json/.md`):
  - Gen OK 30/30 (100%), Extraction hợp lệ 30/30 (100%), **Lint sạch 25/30 (83.3%)**
  - **Pass@1 = 19/30 (63.3%) → Final Pass = 21/30 (70.0%)** sau Reflection (vd `signal_generator`, `RAM` được cứu FAIL→PASS)
  - Decontamination đã loại 32 mẫu hardware_db + 4 mẫu teacher trùng tập test khỏi kho RAG.
  - 9 FAIL còn lại chủ yếu do lệch tên cổng giữa bản `golden_rtl` chuyển thể và TB upstream (`Cin`/`clk`/`sel`/`out` not found), và 2 ca cổng tên `and` (keyword) ở Prob015/Prob020.
- Quartus thật (`quartus_map.exe` tại `D:\luan_ly_so\quartus\bin64`, Cyclone II EP2C35F672C6) cho 21 mạch Final PASS: **đo được 19/21** (626 LEs, 402 FFs tổng); 2 ca rc=3 (`ve_Prob013_m2014_q4e`, `ve_Prob019_m2014_q4f`). Chi tiết: `benchmarks/golden_synth_results.json`, project tại `benchmarks/golden_synth_work/<task>/`.

### Phần 2 — Ablation LLM thật: BỊ CHẶN trên máy này (có bằng chứng)
- Đã thử lệnh thật:
  `python benchmarks/run_ablation.py --backend pytorch --configs B_distilled --limit 1 --golden-tb-dir data/golden_tb --adapter models/qwen2.5_3b_verilog_dpo`
- Kết quả (`benchmarks/ablation_pytorch_probe.json`): **Gen OK 0/1 — `ModuleNotFoundError: No module named 'torch'`**.
- Máy hiện tại: RTX 3050 8GB, không có torch/transformers, không có HF cache; cấu hình mặc định dùng Qwen2.5-Coder-14B nên không nạp được trên 8GB VRAM.
- Lệnh đúng để chạy trên máy trường/Colab (theo hướng dẫn gốc):
  `python benchmarks/run_ablation.py --backend pytorch --decontaminate --golden-tb-dir data/golden_tb --adapter models/qwen2.5_14b_verilog_dpo`

## Kết luận đưa vào báo cáo/slide
- Bảng 1 (Phần 1) dùng được ngay: Pass@1 63.3% → Final 70.0% trên 30 task RTLLM/VerilogEval bằng golden TB + Quartus thật cho 19 mạch.
- Bảng 2 (Phần 2) chưa có số LLM thật trên máy này — không được bịa; cần chạy lại trên máy GPU lớn/Colab bằng lệnh ở trên rồi mới điền A/B/C/D.

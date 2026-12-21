# Hướng dẫn Chạy Eval Chuẩn Quốc Tế (`RTLLM` / `VerilogEval`) & Ablation Study

> Tài liệu hướng dẫn nhanh để mang sang máy trường (hoặc máy cấu hình cao hơn) chạy bổ sung 2 phần thực nghiệm nâng cao cho báo cáo Đồ án 3 / bài báo IEEE từ repo `Do_An_3`.

---

## 1. Chuẩn bị môi trường trên máy mới

1. Mở terminal tại thư mục dự án `Do_An_3` (ví dụ `D:\altera\13.0sp1\BTVN\Do_An_3`).
2. Đảm bảo đã có **Python 3.10+**, **ModelSim** (`vlog`/`vsim`, hoặc `iverilog`/`vvp`) và **Quartus II** (`quartus_map.exe`) trong `PATH`.
3. Cài các thư viện Python cần thiết (nếu máy mới chưa có):
   ```powershell
   python -m pip install -r camunda_web\requirements_web.txt
   ```
4. Nếu chạy bằng mô hình AI local (`--use-distilled`), kiểm tra thư mục `models/` đã có trọng số (`qwen2.5_3b_verilog_dpo` hoặc `qwen2.5_14b_verilog_dpo`).

---

## 2. Phần 1 — Chạy Eval trên bộ Benchmark Chuẩn Quốc Tế (`RTLLM` + `VerilogEval`)

Bộ testbench chuẩn đã được tích hợp sẵn trong `data/golden_tb/` (kèm danh mục `data/golden_tb/MANIFEST.json`):
- **VerilogEval:** các bài `ve_Prob001_zero.v` $\rightarrow$ `ve_Prob020_mt2015_eq2.v`
- **RTLLM v1 & v2:** `rtllm1_adder_8bit/16bit/32bit`, `rtllm1_signal_generator`, `rtllm2_JC_counter`, `rtllm2_RAM`, `rtllm2_accu`, `rtllm2_adder_pipe_64bit`, `rtllm2_alu`, `rtllm2_asyn_fifo`

### Cách thực hiện:
1. Kiểm tra (hoặc tải bổ sung nếu thiếu) dữ liệu golden testbench:
   ```powershell
   python benchmarks/fetch_golden_tb.py
   ```
2. Chạy đánh giá các thiết kế đối chiếu với bộ `data/golden_tb/` thông qua `agent/run_spec2rtl.py` hoặc `agent/model_flow.py` để ghi nhận:
   - Tỷ lệ biên dịch sạch AST Linter (`0` latch, `0` dangling, `0` race).
   - Tỷ lệ `Pass@1` và `Final Pass` sau vòng lặp sửa lỗi (Reflection tối đa 3 vòng) trên Golden Testbench.
   - Tài nguyên tổng hợp thực tế (`LEs`, `FFs`, `Pins`) trên Quartus II.

---

## 3. Phần 2 — Chạy Ablation Study (`benchmarks/run_ablation.py`)

Mục đích: Chứng minh từng thành phần trong kiến trúc 5 cụm thực sự có đóng góp vào độ chính xác cuối cùng, tránh bị hội đồng hỏi *"Nếu chỉ gọi thẳng LLM không cần RAG/Linter/Reflection thì sao?"*.

### Cách chạy:
```powershell
python benchmarks/run_ablation.py
```
*(Có thể xem tham số dòng lệnh bằng `python benchmarks/run_ablation.py --help` để chọn số lượng mẫu, mô hình, hoặc chế độ chạy).*

### Các cấu hình đối chứng nên xuất thành bảng trong báo cáo:
1. **Baseline (LLM thuần):** Không RAG, không Linter/Reflection.
2. **+ Hybrid RAG (`knowledge_matcher.py`):** Bổ sung truy xuất RRF 4 tín hiệu từ `hardware_db.json`.
3. **+ AST Linter (`verilog_linter.py`):** Bổ sung kiểm tra tĩnh & chuẩn hóa Verilog-2001.
4. **Full Pipeline (+ Reflection 3 vòng & Oracle):** Đầy đủ vòng lặp tự sửa (`reflection_db.json` + ModelSim/Python Reference Oracle).

---

## 4. Gợi ý đưa vào Báo cáo / Slide Bảo vệ

- **Bảng 1 (Benchmark chuẩn quốc tế):** Trình bày kết quả chạy trên tập `RTLLM` & `VerilogEval` (`Pass@1`, `Final Pass`, số mạch qua Quartus).
- **Bảng 2 (Ablation Study):** Cho thấy tỷ lệ Pass tăng dần qua từng lớp (`Baseline` $\rightarrow$ `+RAG` $\rightarrow$ `+Linter` $\rightarrow$ `Full Pipeline`) để khẳng định giá trị khoa học và kỹ thuật của hệ thống.

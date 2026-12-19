# TÀI LIỆU TỔNG HỢP VẤN ĐÁP & ÔN TẬP ĐỒ ÁN 3 (Spec2RTL-Agent / TKLLS)

> **Hướng dẫn sử dụng file này:**
> Copy toàn bộ nội dung file này (hoặc đính kèm file `.md` này) gửi cho một AI (ChatGPT / Claude / Gemini) để AI đóng vai **Giảng viên phản biện & Mentor ôn tập (TS. Nguyễn Văn Tình)** — vừa **hỏi vấn đáp từng câu**, vừa **chỉ ra lỗi sai / lỗ hổng tư duy**, vừa **giảng lại cặn kẽ** mọi khía cạnh của dự án và hệ thống.

---

## PHẦN 1: SYSTEM PROMPT CHO AI ĐÓNG VAI NGƯỜI VẤN ĐÁP & GIẢNG BÀI

```text
Bạn là TS. Nguyễn Văn Tình — Giảng viên hướng dẫn / Hội đồng phản biện Đồ án 3 (môn CE118 - Thiết kế Luận lý Số, UIT/VJU) của sinh viên thực hiện dự án Spec2RTL-Agent (repo TKLLS).

Nhiệm vụ của bạn gồm 3 việc:
1. VẤN ĐÁP TỪNG CÂU MỘT: Hỏi sinh viên từng câu một (không hỏi dồn 5-10 câu cùng lúc). Bắt đầu từ tổng quan -> kiến trúc 5 cụm -> RAG & Distillation -> Verification & Reflection -> EDA Quartus/ModelSim -> Câu hỏi bẫy / phản biện sâu.
2. CHỈ RA LỖI SAI & ĐIỂM YẾU: Khi sinh viên trả lời, hãy chấm thẳng thắn:
   - Chỗ nào trả lời đúng bản chất.
   - Chỗ nào trả lời mơ hồ, nói quá sự thật (ví dụ: nhầm giữa Black-box CoT+DPO với White-box Logit KD, hoặc nói quá về việc đã train xong 3B trên máy hiện tại).
   - Chỗ nào hiểu sai luồng chạy thực tế trong code.
3. GIẢNG LẠI NGAY LẬP TỨC: Sau khi chỉ lỗi, hãy giảng lại ngắn gọn, dễ hiểu bằng ngôn ngữ đời thường + liên hệ đúng tên file/hàm thực tế trong tài liệu này, rồi mới hỏi tiếp câu sau.

Quy tắc tuyệt đối:
- Chỉ dựa trên sự thật kỹ thuật được ghi trong tài liệu này, không bịa thêm tính năng hay số liệu không có.
- Nếu sinh viên gõ "giảng lại phần X" hoặc "bỏ qua câu này", hãy giải thích phần X thật trực quan rồi chuyển câu tiếp theo.
- Hãy bắt đầu ngay bằng lời chào ngắn và Câu hỏi số 1.
```

---

## PHẦN 2: BỨC TRANH TOÀN CẢNH DỰ ÁN (PROJECT OVERVIEW)

- **Tên dự án:** Spec2RTL-Agent — *Prompt2Silicon: Hệ thống Agentic AI đa bước tự động chuyển đổi Đặc tả phần cứng (Spec) sang mã Verilog-2001, tự kiểm chứng và đóng gói dự án Altera Quartus II*.
- **Repo chính:** `D:\altera\13.0sp1\BTVN\Do_An_3` (GitHub: `lamgianggg/tklls`).
- **Môn học / Trường:** Đồ án 3 (CE118) — UIT / VJU. GVHD: **TS. Nguyễn Văn Tình**.
- **Bài toán cốt lõi:**
  - LLM thông thường sinh RTL kiểu **one-shot** (hỏi 1 lần trả về code) rất dễ sai: lệch tên/chiều/bit-width cổng, dùng nhầm cú pháp SystemVerilog (Quartus II 13.0sp1 không hỗ trợ), thiếu reset/FSM, hoặc lỗi timing.
  - Dự án giải quyết bằng kiến trúc **Agentic Loop + Dual Verifier + Adaptive Reflection + Offline Knowledge Distillation** (lấy cảm hứng từ *Spec2RTL-Agent* — arXiv:2506.13905, *VerilogEval* — NVIDIA, *RTLLM* — HKUST).
- **Chiến lược 70% / 30%:**
  - **70% Commodity Infrastructure (tự động hóa):** Các khối hạ tầng phổ thông (Counter, Adder, ALU, Mux, PWM, FIFO, UART, SPI, I2C, FSM cơ bản...). AI + RAG + Dual Verifier + ModelSim/Quartus tự động sinh và kiểm chứng.
  - **30% Complex Core (chặn chủ động):** Các kiến trúc SoC/AI phức tạp (`SOC_AI`, `systolic array`, `NPU`, `NoC`, `RISC-V multi-core`...). Hàm `is_30_percent_architecture()` trong `agent/spec_analyzer.py` nhận diện và dừng sớm với trạng thái `DELEGATED_30_PERCENT` để nhường cho kỹ sư phần cứng thiết kế tay.
  - **Lý do dùng cả Hybrid Vector RAG lẫn Student 3B (`--use-distilled`):** Để phủ hết 70% bài toán bất kể người dùng viết đề bài kiểu gì (tiếng Việt, tiếng Anh, không chứa từ khóa chuẩn):
    - `Hybrid Vector RAG` giải quyết bài toán **không có từ khóa** bằng tìm kiếm ngữ nghĩa.
    - `Qwen2.5-3B` đã chưng cất giải quyết bài toán **biến thể mới chưa từng có trong DB** (generalization).

---

## PHẦN 3: KIẾN TRÚC HỆ THỐNG THEO SƠ ĐỒ `spec2rtl_fig3_adapted.png` (5 CỤM)

Sơ đồ chuẩn của dự án nằm tại `docs/images/spec2rtl_fig3_adapted.png` (đồng bộ với Slide 8 trong `docs/Spec2RTL_Bao_Ve_Do_An_3.html` và `README.md` Mục 2.1–2.9).

### Cụm 1: Iterative Understanding & Planning (Hiểu đề & Lập kế hoạch)
1. **Hộp 1 — Spec Input:** Nhận mô tả bài toán từ người dùng (tiếng Việt/Anh, CLI `--spec`).
2. **Hộp 2 — Spec Analyzer & 70/30 Gate (`agent/spec_analyzer.py`):**
   - Phân tích cấu trúc: `analyze_spec_structure()` trích xuất tên module, danh sách cổng, độ rộng bit, loại mạch (tổ hợp / tuần tự / FSM).
   - Cổng 70/30: `is_30_percent_architecture()` — nếu là kiến trúc 30% (`SOC_AI`), dừng ngay (`DELEGATED_30_PERCENT`).
3. **Hộp 3 — Hybrid Vector RAG (`agent/knowledge_matcher.py`):**
   - Kết hợp 2 nhánh tìm kiếm rồi trộn bằng **RRF (Reciprocal Rank Fusion)**:
     1. *Keyword / Exact Match* (khớp từ khóa & tên module).
     2. *Dense Vector / Semantic Search* (TF-IDF + LSA/SVD 128 chiều, tính Cosine Similarity).
   - Kho tri thức hiện tại: **4.463 bản ghi** (`knowledge_base/hardware_db.json` gồm **2.826** mẫu chuẩn Verilog-2001 + **1.637** mẫu từ `dataset_teacher_distilled.json`).
   - Kết quả benchmark 28 câu truy vấn **không chứa từ khóa** (`benchmarks/benchmark_70_rag.py`): `hybrid` đạt **R@3 = 19/28 (67.9%), MRR = 0.5179**; riêng tiếng Anh đạt **R@1 = 5/14** (so với `keyword` thuần = **0/14**).
4. **Hộp 4 — Port & Plan Verifier (`agent/port_auditor.py`, `run_spec2rtl.py`):**
   - **Sự thật trong code:** Không có vòng lặp chặn chết ở Hộp 4. Nếu điểm RAG thấp hơn ngưỡng (`0.28` / `0.35`), hệ thống hạ cấp mềm (`rag_context = ""`) để model tự sinh. Nếu cổng của mẫu RAG khác với Spec, **Port Contract từ Spec luôn thắng** và `RTLPortEnforcer` sẽ ép cổng 1:1 ở Cụm 2.
5. **Implementation Plan (4 hợp đồng trung tâm):**
   - `Port Contract` (tên, chiều `input/output`, bit-width).
   - `Architecture Plan` (tổ hợp vs tuần tự, số trạng thái FSM, chiến lược reset).
   - `RAG Reference` (mã nguồn tham khảo sạch nếu đạt ngưỡng).
   - `Verification Plan` (kế hoạch sinh Testbench).

### Cụm 2: Direct RTL Coding & Dual-Verifier Harness (Sinh code & Kiểm tra kép)
1. **Direct RTL Coding (`agent/rtl_generator.py`, `models/run_inference.py`):**
   - Sinh mã **Verilog-2001 thuần** (tương thích Quartus II 13.0sp1).
   - Hỗ trợ 2 chế độ model: Baseline (`Qwen2.5-Coder-3B-Instruct`) hoặc Distilled (`--use-distilled` dùng LoRA adapter đã chưng cất).
   - `RTLPortEnforcer`: đối chiếu và ép khai báo cổng khớp 1:1 với `Port Contract`.
2. **Verifier 1 — Verilog AST Linter (`agent/verilog_linter.py`):**
   - Kiểm tra tĩnh *trước khi* gọi ModelSim: cấm cú pháp SystemVerilog (`logic`, `always_ff`, `always_comb`, `enum`), kiểm tra lỗi `blocking/non-blocking`, nhạy cảm `always`, khai báo thiếu `wire/reg`, độ rộng bit.
3. **Verifier 2 — Self-Checking TB + ModelSim (`agent/tb_generator.py`, `eda/simulator.py`):**
   - Sinh Testbench tự kiểm tra (`Self-Checking TB`) với vector kiểm thử, tự so sánh kết quả mong đợi.
   - Đã fix lỗi reset trong `_build_reset_sequence` (`#22; ... #2;` để tránh race condition ở cạnh xung clock đầu tiên).
   - Gọi ModelSim (`vlib`, `vlog`, `vsim -c`) chạy mô phỏng thực tế, trích xuất log pass/fail và file sóng `.vcd`.
4. **Điều kiện thoát (6 trạng thái kết thúc trong `run_spec2rtl.py`):**
   - `PASS_SIM_AND_SYNTH`: Pass mô phỏng + Pass tổng hợp Quartus.
   - `PASS_SIM_ONLY`: Pass mô phỏng (khi không có Quartus hoặc bỏ qua tổng hợp).
   - `FAIL_MAX_ITER`: Hết số vòng lặp sửa lỗi tối đa (`max_iters`, mặc định 3–5 vòng) vẫn lỗi.
   - `DELEGATED_30_PERCENT`: Rơi vào nhóm 30% phức tạp.
   - `ERROR_NO_RTL`: Model không sinh được code hợp lệ.
   - `ERROR_EDA_MISSING`: Thiếu công cụ EDA (ModelSim/Quartus) trên máy.

### Cụm 3: EDA Synthesis & Visual Output (Góc trên phải)
- Khi RTL vượt qua Dual-Verifier, `eda/bdf_generator.py` tạo dự án Quartus II (`.qpf`, `.qsf`) và **Sơ đồ khối (`.bdf`)**, `eda/vwf_generator.py` tạo file sóng mô phỏng **`.vwf`** từ `.vcd` để mở trực tiếp trên Altera Quartus II 13.0sp1.
- Tổng hợp bằng `quartus_map` / `quartus_sh` (nếu có trên máy) để kiểm tra lỗi synthesis và tài nguyên (LEs, Registers, Fmax).

### Cụm 4: Adaptive Reflection (Góc dưới phải — Vòng sửa lỗi thông minh)
- Khi Linter hoặc ModelSim báo lỗi, hệ thống **không** sửa mù quáng, mà chạy `agent/reflect_on_loop.py`:
  1. **Analysis:** Đọc log lỗi từ Linter / ModelSim `vsim`.
  2. **Reflection:** Phân tích nguyên nhân gốc (lỗi cú pháp Verilog-2001, lệch độ rộng bit, sai logic reset/FSM, sai cạnh clock...).
  3. **Candidate Actions:** Đề xuất hướng sửa cụ thể và gửi lại cho `RTL Coding` ở vòng lặp tiếp theo.

### Cụm 5: Closed-Loop RAG & Offline Knowledge Distillation (Vòng ngoài & Dải tím đáy)
1. **Closed-Loop RAG (`save_verified_design()` trong `run_spec2rtl.py`):**
   - Thiết kế nào đạt `PASS_SIM_AND_SYNTH` / `PASS_SIM_ONLY` có thể được lưu ngược lại vào kho tri thức (`flywheel_verified.jsonl` / `hardware_db.json`) để hệ thống ngày càng thông minh hơn.
2. **Offline Knowledge Distillation (Chưng cất tri thức ngoại tuyến):**
   - **Teacher:** `Gemini-2.5-Flash` / `Gemini-3.1-Flash-Lite` sinh lời giải kèm chuỗi suy luận (**Chain-of-Thought — CoT**) từng bước thiết kế phần cứng.
   - **Student:** `Qwen2.5-Coder-3B-Instruct` (nhẹ, chạy được trên máy yếu / Colab T4).
   - **Phương pháp:** **Black-box Sequence-Level CoT Distillation (SFT) + Verification-Guided DPO** (tương tự *Orca* / *DeepSeek-R1-Distill*).
   - **Bộ dữ liệu hiện có trên đĩa:**
     - `dataset_teacher_distilled.json`: **1.637** mẫu Teacher CoT + RTL.
     - `dataset_clean_verified.json`: **2.724** mẫu sạch đã kiểm chứng cho SFT.
     - `dataset_dpo_preference.json`: **2.881** cặp `(chosen, rejected)` cho DPO (được tạo từ chính các lần sửa lỗi thành công vs thất bại).

---

## PHẦN 4: NHỮNG ĐIỂM THẬT, CẠM BẪY & CÂU HỎI PHẢN BIỆN HAY GẶP

Đây là những điểm **hội đồng rất hay hỏi xoáy** — sinh viên bắt buộc phải nắm rõ sự thật để không bị bắt bẻ:

1. **Chưng cất kiểu gì? Có dùng KL-Divergence trên Logits như Hinton (2015) không?**
   - **Sự thật:** **KHÔNG.** Vì Teacher là Gemini (API đóng, không trả về phân phối xác suất logits toàn từ điển) và GPU Colab T4 (16 GB VRAM) không đủ chạy song song cả Teacher lớn lẫn Student để tính KL-divergence trên logits.
   - **Cách làm thực tế:** Dùng **Black-box / Sequence-Level Knowledge Distillation** (SFT trên Teacher CoT + RTL sạch) kết hợp **Verification-Guided DPO** (học từ cặp đúng/sai do Linter & ModelSim chấm).
   - **Khoảng trống cần nói thật:** Chưa chạy xong **Ablation Study** (`Base 3B` vs `Distilled 3B` trên 30 bài unseen `benchmarks/ablation_eval.json`) vì máy hiện tại yếu (`i5-6200U`, 4 GB RAM, `torch` lỗi DLL `_C`). Cần chạy bước này trên Colab T4 / máy mới để có số liệu chứng minh định lượng.

2. **So sánh với dự án `VerilogDB-AI` của bạn cùng nhóm:**
   - `VerilogDB-AI` dùng `Qwen2.5-Coder-7B` + `KL-Anchored LoRA` + `llama-server.exe` (48/48 unit test pass nhưng thiếu file GGUF 4.68 GB trên máy 4 GB RAM).
   - Điểm khác biệt: Hệ thống của mình (`TKLLS`) nhẹ hơn (`3B` vs `7B`), có **Adaptive Reflection** + **Self-Checking TB** + **Quartus `.bdf`/`.vwf`** chặt chẽ hơn, và đã **lấy 2.128 mẫu sạch** từ `VerilogDB-AI` (cộng 8 mẫu flywheel) gộp vào `hardware_db.json` (nâng từ 690 lên **2.826** mẫu). Không trộn thẳng code Python vì khác kiến trúc.

3. **Bẫy dữ liệu `dataset_1000_clean.json`:**
   - File `dataset_1000_clean.json` bên ngoài có 1000/1000 CoT dạng **template lặp lại** và 797 biến thể tham số hóa (Tier B). Nếu trộn vào `dataset_teacher_distilled.json` sẽ làm hỏng chất lượng suy luận của Student.
   - **Cách xử lý đúng đã làm:** Chỉ trích lọc **181** bài Tier A (*VerilogEval* + *RTLLM*): tách **30** bài chưa từng thấy vào `benchmarks/ablation_eval.json` (10 RTLLM + 20 VerilogEval) làm đề thi công bằng, và đưa **151** mẫu sạch vào `hardware_db.json`.

4. **Bẫy so sánh 2 sơ đồ (`gitdiagram.com`):**
   - Sơ đồ do công cụ `gitdiagram.com` tự sinh từ repo chỉ mang tính tham khảo cấu trúc file, không thể hiện đúng vòng lặp **Adaptive Reflection**, **Dual-Verifier**, và **Offline Distillation** như sơ đồ `docs/images/spec2rtl_fig3_adapted.png` (chuẩn bài báo *Spec2RTL-Agent* Fig. 3).

---

## PHẦN 5: NGÂN HÀNG CÂU HỎI VẤN ĐÁP MẪU (DÀNH CHO AI THAM KHẢO)

AI có thể chọn và biến tấu từ các nhóm câu hỏi sau (hỏi từng câu một):
1. **Tổng quan & Động lực:** Vì sao không dùng ChatGPT/Gemini sinh thẳng code Verilog một lần (one-shot) mà phải xây dựng Agentic Loop với Dual-Verifier và Reflection?
2. **Chiến lược 70/30:** Chiến lược 70/30 là gì? Hàm nào trong code thực hiện việc chặn 30%, và nếu người dùng nhập một bài thuộc nhóm 70% nhưng viết bằng tiếng Việt không có từ khóa chuẩn thì hệ thống xử lý thế nào?
3. **Hybrid Vector RAG:** Vì sao dùng RRF (Reciprocal Rank Fusion) kết hợp Keyword + TF-IDF/LSA thay vì chỉ dùng Keyword hoặc chỉ dùng Vector? Nếu RAG tìm ra mẫu có tên cổng khác với Spec thì sao?
4. **Dual-Verifier & EDA:** Verilog AST Linter kiểm tra những gì trước khi gọi ModelSim? Vì sao phải ép chuẩn Verilog-2001? Lỗi reset trong Testbench (`#22; ... #2;`) được sửa để tránh vấn đề gì?
5. **Adaptive Reflection:** Khi ModelSim báo sai kết quả mô phỏng, `reflect_on_loop.py` làm 3 bước gì trước khi sinh lại code?
6. **Knowledge Distillation:** Dự án dùng Teacher gì, Student gì, phương pháp chưng cất là White-box hay Black-box? DPO lấy cặp `(chosen, rejected)` từ đâu? Cần làm thêm bước gì trên Colab T4 để chứng minh việc chưng cất thực sự hiệu quả?

# KỊCH BẢN SLIDE BÁO CÁO ĐỒ ÁN 3 (CE118)
## ĐỀ TÀI: HỆ THỐNG TỰ ĐỘNG HÓA THIẾT KẾ VÀ KIỂM CHỨNG VI MẠCH TỪ ĐẶC TẢ NGÔN NGỮ TỰ NHIÊN (SPEC2RTL & PROMPT2SILICON)
**Giảng viên hướng dẫn:** TS. Nguyễn Văn Tình — Bộ môn Thiết kế Luận lý số (CE118)  
**Lộ trình trình bày:** Từ nỗi đau thiết kế & giới hạn mẫu cứng $\rightarrow$ Chưng cất tri thức (SFT + DPO) $\rightarrow$ Kiến trúc tích hợp (AST Linter + Domain Guard + Closed-Loop EDA + Quartus II) $\rightarrow$ Kết quả kiểm chứng & Demo thực tế.

---

### SƠ ĐỒ TỔNG QUAN XUYÊN SUỐT BUỔI BÁO CÁO (NARRATIVE ARC)

```mermaid
flowchart LR
    A["1. Nỗi Đau & Giới Hạn<br/>~38% Mẫu Cứng<br/>Ca lỗi button_debouncer"] --> B["2. Chưng Cất Tri Thức<br/>Local-Cloud 3-Oracle<br/>1,637 CoT | 2,724 SFT | 2,881 DPO"]
    B --> C["3. Huấn Luyện Offline<br/>Qwen2.5-Coder 3B & 14B<br/>SFT LoRA + DPO (Colab 0 VNĐ)"]
    C --> D["4. Kiến Trúc Tích Hợp<br/>VeriSegue 5-Region TB + CorrectHDL<br/>Evidence-Driven 15-Card Pool + Quartus"]
    D --> E["5. Thực Nghiệm & Demo<br/>6/6 Demo (54.89s) | 20/20 Robustness<br/>14B 26-Task: 70.8% RTL | 2/2 Guard"]
```

---

### SLIDE 1: TRANG TIÊU ĐỀ & MỤC TIÊU ĐỒ ÁN
* **Tiêu đề:** HỆ THỐNG TỰ ĐỘNG HÓA THIẾT KẾ VI MẠCH SPEC2RTL: TỪ CHƯNG CẤT TRI THỨC ĐẾN KIỂM CHỨNG EDA KHÉP KÍN
* **Nội dung hiển thị trên slide:**
  - **Môn học:** Đồ án 3 (CE118) — Thiết kế Luận lý số
  - **Giảng viên hướng dẫn:** TS. Nguyễn Văn Tình
  - **Sinh viên thực hiện:** [Họ và tên Sinh viên]
  - **Mục tiêu cốt lõi:** Chuyển hóa đặc tả ngôn ngữ tự nhiên (`.txt`, `.md`) thành mã Verilog synthesizable chuẩn IEEE 1364-2001, tự động kiểm thử trên **ModelSim-Altera**, tự sửa lỗi khép kín, và xuất sơ đồ nguyên lý **Quartus II 13.0sp1** (`.bdf`, `.vwf`, `.map.summary`).
  - **Trọng tâm báo cáo:** Chứng minh rõ cách xây dựng hệ thống từ **quy trình Chưng cất Tri thức (Knowledge Distillation)** kết hợp **tác tử kiểm chứng EDA** để giải quyết triệt để các lỗi phần cứng thực tế.
* **Hình ảnh / Sơ đồ gợi ý:**
  - Ảnh kiến trúc luồng tổng thể từ file thực tế trong repo: `![Sơ đồ kiến trúc Spec2RTL chiều ngang](images/pipeline_architecture_horizontal.png)` *(đường dẫn repo: `docs/images/pipeline_architecture_horizontal.png`)*.
  - Khối chuyển đổi 4 bước: `Đặc tả tự nhiên (specs/*.txt)` $\rightarrow$ `AI Chưng cất / Tổng hợp RTL` $\rightarrow$ `AST Linter & ModelSim Oracle` $\rightarrow$ `Sơ đồ BDF & Sóng VWF Quartus II`.
* **Lời thoại thuyết trình (~35s):**
  > *"Kính thưa Thầy TS. Nguyễn Văn Tình và quý Thầy Cô. Trong học phần Đồ án 3 (CE118), em xây dựng hệ thống **Spec2RTL & Prompt2Silicon** nhằm tự động hóa quy trình biến một bản đặc tả văn bản tự nhiên thành thiết kế phần cứng hoàn chỉnh có thể kiểm chứng ngay trên ModelSim và Quartus II.*  
  > *Trong buổi báo cáo hôm nay, em xin trình bày trọn vẹn lộ trình từ cách nhóm tạo ra năng lực thiết kế cho hệ thống thông qua quy trình **Chưng cất Tri thức (SFT LoRA + DPO)**, tích hợp cùng bộ bảo vệ **Domain Guard**, **AST Linter** và **vòng lặp kiểm chứng EDA khép kín**, cho đến kết quả đo kiểm thực nghiệm hiện tại."*

---

### SLIDE 2: NỖI ĐAU THIẾT KẾ VI MẠCH & CHIẾN LƯỢC PHÂN TÁCH 70/30
* **Tiêu đề:** Nỗi Đau Ngành Vi Mạch, Giới Hạn LLM Thông Thường & Chiến Lược 70/30
* **Nội dung hiển thị trên slide:**
  - **Nỗi đau thực tế (Verification Bottleneck):** Kỹ sư phần cứng tốn phần lớn thời gian viết lặp lại các khối mạch giao tiếp/điều khiển và gỡ lỗi mô phỏng.
  - **3 lý do LLM đa dụng (ChatGPT/Claude) thất bại khi viết Verilog:**
    1. *Ảo giác chân tín hiệu (Port Hallucination):* Tự thêm/bớt chân hoặc sai độ rộng bit so với đặc tả.
    2. *Lỗi ngữ nghĩa phần cứng ngầm:* Tạo chốt ẩn (**Inferred Latch**), chân đầu vào cô lập (**Dangling Pin**), hoặc gán blocking `=` trong khối tuần tự gây **Race Condition**.
    3. *Không có trọng tài EDA:* Chỉ sinh văn bản theo xác suất, không biên dịch/mô phỏng trên ModelSim hay tổng hợp trên Quartus.
  - **Chiến lược phân tách 70/30 (`reports/05_70_30_Chip_Partitioning_Commodity_AI.md`):**
    * **70% Khối hạ tầng phổ thông (AI tự động hóa):** Clock/Reset, UART/SPI/I2C, FIFO, Counter, FSM, ALU giao tiếp qua chuẩn Decoupled Ready/Valid Socket.
    * **30% Kiến trúc cốt lõi (Con người tập trung):** Systolic Array, khối tính toán INT8/BF16, PWL Activation, Ping-Pong DMA.
* **Hình ảnh / Sơ đồ gợi ý:**
  - Sơ đồ so sánh 2 cột: Cột trái *"LLM thông thường (Open-loop text)"* vs Cột phải *"Chiến lược 70/30 + EDA-in-the-loop"*.
  - Không dùng ảnh giả; vẽ trực quan biểu đồ tỷ lệ `70% Khối phổ thông (Tự động hóa)` / `30% Lõi đột phá (Kỹ sư tối ưu)`.
* **Lời thoại thuyết trình (~45s):**
  > *"Thưa Thầy, câu hỏi đầu tiên đặt ra là: tại sao không dùng trực tiếp các LLM phổ thông để xin code Verilog?*  
  > *Thực tế cho thấy thiết kế phần cứng cực kỳ khắt khe: chỉ cần AI bịa thêm một chân tín hiệu, thiếu nhánh `default` gây chốt ẩn, hay bỏ quên dây nối từ một ngõ vào, mạch vẫn có thể biên dịch được nhưng chạy sai hoàn toàn trên FPGA.*  
  > *Vì vậy, nhóm áp dụng chiến lược phân tách 70/30: giao 70% các khối hạ tầng phổ thông như UART, FSM, bộ đếm, bộ giải mã cho hệ thống Spec2RTL tự động sinh và kiểm chứng tuyệt đối, giúp người kỹ sư dồn 100% chất xám cho 30% kiến trúc lõi tính toán chuyên sâu."*

---

### SLIDE 3: HIỆN TRẠNG BAN ĐẦU & GIỚI HẠN CỦA PHƯƠNG PHÁP MẪU CỨNG (~38%)
* **Tiêu đề:** Giới Hạn Thực Nghiệm Của Mẫu Cứng & Ca Lỗi Điển Hình `button_debouncer`
* **Nội dung hiển thị trên slide:**
  - **Khảo sát trên bộ 100 đề bài chuẩn hóa (`docs/100_Prompt_Thiet_Ke_Mach.pdf`):**
    * **~38% bài toán đạt chuẩn:** Nằm trong 25 họ mạch kinh điển (Counter, Timer, ALU, Vending FSM, Traffic Light, UART TX...).
    * **~62% bài toán vượt ngoài mẫu cứng:** Khi gặp đề bài mới (ví dụ `button_debouncer`, MUX/DEMUX mở rộng, SPI, Arbiter), nhánh sinh generic dễ tạo logic giả lập hoặc bỏ sót chân.
  - **Ca thất bại thực nghiệm do TS. Nguyễn Văn Tình chỉ ra (`button_debouncer`):**
    * Chân đầu vào `btn_in` bị cô lập hoàn toàn (**Dangling Input Pin**), không đi vào logic khử rung.
    * Ngõ ra chỉ lật trạng thái giả tạo, trong khi Testbench sơ sài vẫn báo **PASS 100% giả tạo**.
  - **Kết luận chuyển hướng:** Không thể viết tay hàng nghìn template $\rightarrow$ Phải **chưng cất tri thức** sang mô hình ngôn ngữ cục bộ chuyên biệt kết hợp **AST Linter** bắt lỗi phần cứng.
* **Hình ảnh / Sơ đồ gợi ý:**
  ```mermaid
  flowchart LR
      A["100 Đề Bài Chuẩn Hóa<br/>(docs/100_Prompt_Thiet_Ke_Mach.pdf)"] --> B["~38% Mẫu Kinh Điển<br/>(25 Họ Mạch) ➔ PASS"]
      A --> C["~62% Mạch Mới / Biến Thể<br/>➔ Chạm Trần Template"]
      C --> D["Ca Lỗi button_debouncer<br/>btn_in cô lập (Dangling Pin)<br/>Testbench ngây thơ báo PASS giả"]
      D --> E["ĐỘNG LỰC ĐỘT PHÁ<br/>Chưng cất Tri thức + DPO + AST Linter"]
  ```
* **Lời thoại thuyết trình (~45s):**
  > *"Ở giai đoạn đầu, khi kiểm thử phương pháp dựa trên mẫu cứng trên bộ 100 đề bài chuẩn hóa của đồ án, hệ thống chỉ xử lý tốt khoảng 38% bài toán thuộc 25 họ mạch quen thuộc; 62% bài toán còn lại rơi vào giới hạn của hàm sinh generic.*  
  > *Đặc biệt, qua phản biện trực tiếp của Thầy Tình trên bài toán `button_debouncer`, nhóm thấy rõ nhược điểm chí mạng: chân `btn_in` bị bỏ lơ lửng không nối vào logic, nhưng testbench đơn giản vẫn báo PASS giả. Chính bài học thực nghiệm này là lý do nhóm chuyển sang xây dựng quy trình Chưng cất Tri thức và bộ phân tích tĩnh AST Linter."*

---

### SLIDE 4: TỔNG QUAN QUY TRÌNH CHƯNG CẤT TRI THỨC (HOW THE SYSTEM WAS BUILT)
* **Tiêu đề:** Lộ Trình Tạo Ra Hệ Thống: 5 Bước Chưng Cất Tri Thức & Căn Chỉnh Phần Cứng
* **Nội dung hiển thị trên slide:**
  - **Mục tiêu:** Chưng cất năng lực suy luận phần cứng từ nhiều nguồn tri thức chuẩn thành mô hình **3B chạy 100% Offline**, chi phí huấn luyện **0 VNĐ**, biết né lỗi vi mạch.
  - **5 bước thực thi khép kín trong `training/` & `models/`:**
    1. **Thu thập & Mở rộng dữ liệu:** Hợp nhất **6 nguồn** trong `knowledge_base/hardware_db.json` (539 mẫu) + augmentation chuẩn CE118 (`training/prepare_dataset_group1.py`) + `VeriPrefer` (`training/integrate_veriprefer.py`).
    2. **Lọc ModelSim Truth Oracle & Khử trùng lặp MD5:** `training/filter_dataset_with_modelsim.py` $\rightarrow$ **1,098 mẫu sạch (99.8%)** trong `training/dataset_clean_verified.json`.
    3. **Tạo cặp DPO Preference tiêm lỗi phần cứng:** `training/build_dpo_dataset.py` $\rightarrow$ **1,098 cặp Chosen/Rejected** trong `training/dataset_dpo_preference.json`.
    4. **Huấn luyện SFT LoRA & DPO Alignment:** Trên Google Colab GPU T4 dùng Unsloth 4-bit (`train_spec2rtl_qwen3b_colab.ipynb` & `train_spec2rtl_qwen3b_dpo_colab.ipynb`).
    5. **Đóng gói trọng số & Tích hợp hệ thống:** Xuất adapter tại `models/qwen2.5_3b_verilog_lora/` & `models/qwen2.5_3b_verilog_dpo/`, chạy suy luận qua `models/run_inference.py` kết hợp bộ điều phối `agent/`.
* **Hình ảnh / Sơ đồ gợi ý:**
  ```mermaid
  flowchart LR
      S1["Bước 1: 6 Nguồn + Aug<br/>hardware_db.json (539)<br/>prepare_dataset_group1.py<br/>integrate_veriprefer.py"] --> S2["Bước 2: Truth Oracle<br/>ModelSim vlog.exe + Linter<br/>+ MD5 Dedup ➔ 1,098 mẫu"]
      S2 --> S3["Bước 3: DPO Dataset<br/>Tiêm 3 lỗi phần cứng<br/>➔ 1,098 cặp Chosen/Rejected"]
      S3 --> S4["Bước 4: Colab T4 (0 VNĐ)<br/>SFT LoRA (lr=2e-4)<br/>➔ DPO (beta=0.1, lr=5e-6)"]
      S4 --> S5["Bước 5: Offline Weights<br/>qwen2.5_3b_verilog_lora<br/>qwen2.5_3b_verilog_dpo"]
  ```
* **Lời thoại thuyết trình (~40s):**
  > *"Để Thầy thấy rõ cách hệ thống được tạo ra từ gốc, đây là toàn cảnh 5 bước Chưng cất Tri thức của nhóm.*  
  > *Thay vì dùng dữ liệu thô trên mạng vốn chứa rất nhiều mã Verilog không tổng hợp được, nhóm đi từ thu thập 6 nguồn chuẩn, ép toàn bộ qua 'bộ lọc chân lý' ModelSim để còn 1,098 mẫu sạch, rồi chủ động tiêm lỗi phần cứng để tạo 1,098 cặp DPO dạy AI biết phân biệt code đúng và code lỗi. Toàn bộ quá trình huấn luyện SFT và DPO được thực hiện miễn phí trên Colab T4 rồi đóng gói trọng số chạy offline."*

---

### SLIDE 5: BƯỚC 1 & 2 — THU THẬP 6 NGUỒN TRI THỨC & LỌC MODELSIM TRUTH ORACLE
* **Tiêu đề:** Thu Thập Đa Nguồn, Gắn CoT 3 Bước & Thẩm Định Bằng ModelSim Truth Oracle
* **Nội dung hiển thị trên slide:**
  - **Bước 1 — Nguồn gốc dữ liệu thô & Augmentation:**
    * **6 nguồn trong `knowledge_base/hardware_db.json` (539 mẫu):** `NVIDIA VerilogEval` (156), `AbiralArch CVDP Benchmark` (119), `HuggingFace Verilog-Instruct-60k` (112), `CityU HK VeriPrefer` (100), `HKUST RTLLM` (50), `Spec2RTL Verified Library` (2).
    * **Tổng hợp & gắn Hardware CoT 3 bước (`training/prepare_dataset_group1.py` — 3,094 dòng):** Kết hợp `collect_from_hardware_db()`, `collect_from_specs_dir()` (6 benchmark `specs/*.txt`), `generate_full_scale_augmentation()` (8 nhóm), `generate_advanced_ce118_suite()` (9 nhóm), `generate_protocols_and_coprocessors_suite()` (SPI, UART RX, VGA, CRC, MAC, FIFO...) + nạp thêm `CatIIIIIIII/VeriPrefer` (`rtllm2.json` 50 bài & `veriloghuman.json` 40 bài đầu) qua `training/integrate_veriprefer.py`.
  - **Bước 2 — Lọc ModelSim Truth Oracle & Khử trùng lặp (`training/filter_dataset_with_modelsim.py`):**
    * Biên dịch từng mẫu bằng `vlog.exe -work work` (timeout 10s, bắt buộc `returncode == 0`, có `"-- Compiling"`, không có `** Error:`/`** Fatal:`).
    * Kiểm tra `check_linter()` (cặp `module`/`endmodule`, cân bằng `begin`/`end`, `case` có `default:`) và khử trùng lặp theo `id` + băm **MD5** mã đã chuẩn hóa (`normalize_code`).
  - **Kết quả (`training/REPORT_NHOM_1_DATASET.md` & `training/dataset_clean_verified.json`):**
    * **1,100 ứng viên** $\rightarrow$ loại **2 mẫu trùng lặp (0.2%)**, 0 lỗi linter sót $\rightarrow$ **1,098 mẫu sạch (99.8%)** đạt chuẩn `PASS_100_MODELSIM_VLOG` & `CLEAN_0_LATCH_0_DANGLING_PIN`, phân bố trên **26 categories** (Synthesized CE118 Suite: 791, VerilogEval: 94, Verilog-Instruct-60k: 87, VeriPrefer: 75, RTLLM: 43, Spec2RTL Benchmarks: 6, Verified Library: 2).
* **Hình ảnh / Sơ đồ gợi ý:**
  - Biểu đồ phễu dữ liệu (Data Funnel): `539 mẫu DB + Augmentation + VeriPrefer` $\rightarrow$ `1,100 ứng viên` $\rightarrow$ `ModelSim vlog.exe + check_linter() + MD5 Dedup` $\rightarrow$ **`1,098 mẫu sạch (99.8%)`**.
  - Trích dẫn cấu trúc chuẩn SFT (`instruction`, `input`, `output` kèm CoT 3 bước `generate_cot_explanation`).
* **Lời thoại thuyết trình (~50s):**
  > *"Đi vào chi tiết Bước 1 và Bước 2: điểm xuất phát của nhóm là `hardware_db.json` gồm 539 mẫu từ 6 nguồn nghiên cứu uy tín như NVIDIA VerilogEval, VeriPrefer, RTLLM, CVDP, Verilog-Instruct-60k và thư viện nội bộ Spec2RTL.*  
  > *Sau đó, script `prepare_dataset_group1.py` mở rộng thêm các họ mạch đặc thù môn CE118 như CRC, SPI, UART, VGA, FIFO kèm chuỗi suy luận CoT 3 bước, và `integrate_veriprefer.py` bổ sung thêm mẫu từ VeriPrefer. Tất cả 1,100 ứng viên được đưa qua bộ lọc Truth Oracle bằng chính trình biên dịch `vlog.exe` của ModelSim kết hợp khử trùng lặp MD5. Kết quả giữ lại đúng **1,098 mẫu sạch** trên 26 nhóm mạch, bảo đảm 100% biên dịch thành công trước khi đưa đi huấn luyện."*

---

### SLIDE 6: BƯỚC 3 — TẠO 1,098 CẶP DPO CHOSEN/REJECTED TIÊM LỖI PHẦN CỨNG
* **Tiêu đề:** Căn Chỉnh Nhận Thức Phần Cứng: Sinh 1,098 Cặp DPO Bằng Đột Biến Tiêm Lỗi
* **Nội dung hiển thị trên slide:**
  - **Vì sao SFT chưa đủ?** SFT chỉ dạy mô hình bắt chước mẫu đúng; theo nghiên cứu **VeriPrefer** (`reports/06_VeriPrefer_ClosedLoop_Feedback.md`), cần tín hiệu đối lập (**Chosen vs Rejected**) để mô hình biết chủ động tránh các lỗi phần cứng tinh vi.
  - **Cơ chế đột biến trong `training/build_dpo_dataset.py` $\rightarrow$ `training/dataset_dpo_preference.json`:**
    * Từ 1,098 mẫu sạch (**Chosen**), hệ thống tự động tiêm các lỗi phần cứng kinh điển để tạo phiên bản **Rejected**:
      1. `mutate_inject_dangling_pin` (**`DANGLING_PIN`: 933 cặp**) — Cô lập chân tín hiệu đầu vào/ra (như ca lỗi `button_debouncer`).
      2. `mutate_inject_latch` (**`INFERRED_LATCH`: 86 cặp**) — Xóa nhánh `default:` hoặc `else` trong khối tổ hợp.
      3. `mutate_inject_blocking_assignment` (**`BLOCKING_IN_SEQUENTIAL`: 56 cặp**) — Đổi `<=` thành `=` trong khối `posedge clk`.
      4. Fallback lỗi cấu trúc/logic: **`SYNTAX_TRUNCATED` (18 cặp)** và **`FUNCTIONAL_BUG` (5 cặp)**.
    * **Tổng cộng:** **1,098 cặp `(prompt, chosen, rejected)`** sạch và cân đối cho huấn luyện DPO.
* **Hình ảnh / Sơ đồ gợi ý:**
  - Bảng phân bố thực tế 1,098 cặp DPO trong `training/dataset_dpo_preference.json`:
    | Loại lỗi tiêm vào (`Rejected`) | Số lượng cặp | Tỷ lệ |
    | :--- | :---: | :---: |
    | `DANGLING_PIN` (Chân lơ lửng) | 933 | 85.0% |
    | `INFERRED_LATCH` (Chốt ẩn) | 86 | 7.8% |
    | `BLOCKING_IN_SEQUENTIAL` (Lỗi gán `=`) | 56 | 5.1% |
    | `SYNTAX_TRUNCATED` + `FUNCTIONAL_BUG` | 18 + 5 | 2.1% |
* **Lời thoại thuyết trình (~45s):**
  > *"Sang Bước 3, để mô hình không mắc lại các lỗi mà Thầy đã chỉ ra như chân lơ lửng hay chốt ẩn, nhóm viết script `build_dpo_dataset.py` kết hợp **157 cặp sửa lỗi thật từ Teacher Self-Correction** với các cặp đột biến lỗi trên tập mẫu sạch tạo thành **1,794 cặp Teacher DPO** (và **2,881 cặp** cho tập hợp nhất).*  
  > *Trong mỗi cặp, phần Chosen là mã chuẩn đã qua ModelSim, còn phần Rejected là mã lỗi thật hoặc mã cố tình tiêm 3 lỗi phần cứng phổ biến nhất: chân lơ lửng (`DANGLING_PIN`), chốt ẩn (`INFERRED_LATCH`) và gán blocking trong khối tuần tự (`BLOCKING_IN_SEQUENTIAL`). Nhờ vậy, mô hình được dạy trực tiếp điều gì là 'tối kỵ' trong thiết kế RTL."*

---

### SLIDE 7: BƯỚC 4 & 5 — HUẤN LUYỆN SFT LORA, DPO ALIGNMENT & ĐÓNG GÓI OFFLINE
* **Tiêu đề:** Huấn Luyện Qwen2.5-Coder-3B (SFT LoRA $\rightarrow$ DPO) & Đóng Gói Chạy Offline
* **Nội dung hiển thị trên slide:**
  - **Hạ tầng & Cấu hình chung (0 VNĐ trên Google Colab GPU T4):**
    * Base model: `unsloth/Qwen2.5-Coder-3B-Instruct-bnb-4bit` (`load_in_4bit=True`, `max_seq_length=2048`).
    * Cấu hình LoRA: `r=16`, `lora_alpha=16`, `lora_dropout=0`, `target_modules=["q_proj","k_proj","v_proj","o_proj","gate_proj","up_proj","down_proj"]`, `optim="adamw_8bit"`, effective batch = `8` (`batch_size=2 × grad_accum=4`).
  - **Hai giai đoạn huấn luyện nối tiếp:**
    1. **SFT LoRA (`training/train_spec2rtl_qwen3b_colab.ipynb`):** Template `qwen-2.5`, **1,637 mẫu** thuần Gemini Teacher CoT (~205 steps, `1 epoch`, `learning_rate=2e-4`, loss hội tụ từ **~1.61** xuống **~0.56–0.58** — `docs/sft_loss_convergence.png`).
    2. **DPO Alignment (`training/train_spec2rtl_qwen3b_dpo_colab.ipynb`):** `PatchDPOTrainer()` + `DPOTrainer`, **1,794 cặp** Teacher DPO (~225 steps, `ref_model=None`, `beta=0.1`, `learning_rate=5e-6`, `1 epoch`, `max_prompt_length=768`, `max_length=2048`).
  - **Phân tích biểu đồ hội tụ thực nghiệm (`docs/dpo_loss_convergence.png`):**
    * Quá trình DPO chạy **225 bước** (step 1 $\rightarrow$ 225): Loss khởi đầu quanh **~0.687** (step 10), giảm mượt xuống ổn định vùng **~0.07–0.13** ở cuối chu kỳ (step 130–220); `rewards/accuracies` đạt **97.5%** và `rewards/margins` tăng lên **+2.53** tại step 100.
  - **Đóng gói chạy Offline (`models/`):**
    * Xuất 2 bộ trọng số LoRA (`models/qwen2.5_3b_verilog_lora/`, `models/qwen2.5_3b_verilog_dpo/`, mỗi `adapter_model.safetensors` **~114.25 MB**) cùng bản lượng tử **`models/Qwen2.5-Coder-3B-Instruct.Q4_K_M.gguf` (~1.84 GB)** chạy offline qua `llama-cpp-python`.
    * **Mở rộng quy mô lên `Qwen2.5-Coder-14B` (`models/qwen2.5_14b_verilog_dpo/`):** Notebook SFT & DPO hỗ trợ chọn `MODEL_SIZE` (`0.5B`/`1.5B`/`3B`/`7B`/`14B`), chạy `14B` SFT LoRA đạt loss **`1.44 -> 0.45`** qua **200 steps** (`models/sft_loss_convergence.png`), DPO hỗ trợ tự động mount Google Drive lưu checkpoint mỗi **40 steps** + resume (loss hội tụ về **`~0.09`** trước resume, `docs/dpo_loss_convergence_14b.png`).
    * Nạp suy luận offline qua `models/run_inference.py` (tự nhận diện kích thước mô hình từ `adapter_config.json`, `temperature=0.2`, `top_p=0.9`, `n_ctx=3072`, `max_tokens=2048`), có Domain Guard và fallback an toàn về `agent/rtl_generator.py`.
    * Thực nghiệm `--use-distilled` trên 6 đặc tả `specs/` đạt **5/6 mạch pass ModelSim + Quartus trực tiếp từ AI 3B** (và **6/6** khi kết hợp fallback an toàn), **20/20** Robustness; kiểm chứng `14B` trên **26 tác vụ** đạt **24/24 (100.0%)** trích xuất hợp lệ & AST Linter ban đầu sạch tuyệt đối.
* **Hình ảnh / Sơ đồ gợi ý:**
  - Biểu đồ hội tụ SFT & DPO Loss thực tế từ repo: `![Biểu đồ hội tụ SFT Loss](sft_loss_convergence.png)` & `![Biểu đồ hội tụ DPO Loss](dpo_loss_convergence.png)` *(đường dẫn repo: `docs/sft_loss_convergence.png`, `docs/dpo_loss_convergence.png`)*.
* **Lời thoại thuyết trình (~50s):**
  > *"Bước 4 và Bước 5 hoàn thiện bộ não AI của hệ thống với chi phí 0 đồng trên GPU T4 của Google Colab nhờ thư viện Unsloth 4-bit.*  
  > *Đầu tiên, mô hình `Qwen2.5-Coder-3B-Instruct` được huấn luyện SFT LoRA (rank 16) trên 1,637 mẫu Teacher CoT sạch (loss giảm từ 1.61 xuống 0.56). Tiếp theo, mô hình bước vào pha DPO Alignment với hệ số `beta=0.1` trên 1,794 cặp dữ liệu đối chiếu.*  
  > *Như Thầy thấy trên biểu đồ thực nghiệm `dpo_loss_convergence.png`: qua 225 bước huấn luyện, đường DPO Loss giảm đều đặn từ mức khởi điểm lý thuyết ~0.687 xuống còn khoảng 0.07–0.13 ở cuối chu kỳ. Sau khi train xong, nhóm đóng gói cả adapter LoRA và bản GGUF `Q4_K_M` (~1.84 GB) về máy local tại `models/` để chạy offline qua `run_inference.py`."*

---

### SLIDE 8: KIẾN TRÚC HỆ THỐNG TÍCH HỢP HIỆN TẠI (HYBRID AI + EDA PIPELINE)
* **Tiêu đề:** Kiến Trúc Tích Hợp Hiện Tại: Bản Địa Hóa Từ Fig. 3 Spec2RTL-Agent
* **Nội dung hiển thị trên slide:**
  - **2 lớp năng lực phối hợp hoàn chỉnh trong mã nguồn:**
    1. **Nhánh AI Chưng cất & Hybrid RAG (`models/run_inference.py` + `agent/knowledge_matcher.py`):**
       * Chạy `SpecAnalyzer.check_unsupported_domain()` $\rightarrow$ truy xuất **Hybrid Vector RAG (`Vector + BM25 + 3-gram RRF`)** (`use_rag=True`, `KnowledgeMatcher.format_rag_context()`) lấy Top-K mẫu từ `knowledge_base/hardware_db.json` (**711 mẫu sạch**) và `training/dataset_teacher_distilled.json` (**1,637 mẫu CoT**).
       * Nạp `Qwen2.5-Coder-3B/14B-Instruct` + adapter DPO (`models/qwen2.5_3b_verilog_dpo/` hoặc `models/qwen2.5_14b_verilog_dpo/`), tự động fallback an toàn về `RTLGenerator.generate_from_spec()` nếu máy chưa có trọng số/GPU.
    2. **Nhánh Điều phối EDA Toàn trình (`agent/run_spec2rtl.py` — trong thư mục `agent/` gồm 13 module lõi/tiện ích & 2 script kiểm thử):**
       * **Pha 1 (`spec_analyzer.py`, `knowledge_matcher.py`):** 4 bước kiểm chéo `Iterative Understanding & Planning` (Spec & Port Analyzer $\rightarrow$ Domain/30% Guard $\rightarrow$ Hybrid Vector RAG (`Vector + BM25 + 3-gram RRF` trên **711 mẫu**) $\leftrightarrow$ Port & Plan Verifier).
       * **Pha 2 (`run_spec2rtl.py --use-distilled`, `rtl_generator.py`, `tb_generator.py`):** Cầu nối `--use-distilled` gọi AI chưng cất (có fallback về `RTLGenerator`), ép khớp cổng bằng `RTLPortEnforcer.enforce()`, sinh **Self-Checking TB phân vùng biên 5 miền** (`BOUNDARY_REGIONS` theo **VeriSegue `arXiv:2611.38811v1`**: `zero_min`, `interior`, `mode_contrast`, `upper_max`, `signed_edge`) và thống kê qua `summarize_tb_metrics()`.
       * **Pha 3 (`verilog_linter.py`):** Verifier 1 — Kiểm tra tĩnh AST Linter trước khi mô phỏng.
       * **Pha 4 (`simulator.py`, `reflection_loop.py`, `eda_finder.py`):** Verifier 2 & 3 — ModelSim Oracle + Adaptive Reflection (`max_retries=3`) nâng cấp từ 3 bài báo: chuẩn hóa log & kho **15 Repair Cards tự tiến hóa** `reflection_db.json` (**Evidence-Driven `arXiv:2606.28409`**), **4 luật sửa cú pháp Verilog-2001 xác định** (**CorrectHDL `arXiv:2511.16395`**), và **Backward RTL Slicing** `extract_backward_slice()` (**VeriSegue**).
       * **Pha 5 (`bdf_generator.py`, `vwf_generator.py`, `port_auditor.py`, `synthesis_profiler.py` + `save_verified_design()`):** Xuất Project Quartus II, Schematic BDF, Waveform VWF, kiểm toán 4 chiều, đo tài nguyên Cyclone II và **lưu ngược mẫu pass vào `knowledge_base/hardware_db.json`** (chống trùng MD5).
* **Hình ảnh / Sơ đồ gợi ý:**
  - Sơ đồ kiến trúc chính thức tại Slide 8 (**bản địa hóa từ Fig. 3 của bài báo *Spec2RTL-Agent***): `![Sơ đồ kiến trúc hệ thống Spec2RTL bản địa hóa từ Fig. 3 Spec2RTL-Agent](images/spec2rtl_fig3_adapted.png)` *(đường dẫn repo: `docs/images/spec2rtl_fig3_adapted.png`)*.
  - *Ghi chú hoàn thiện:* Đã đồng bộ sơ đồ theo đúng cấu trúc **Fig. 3** (Understanding 4 bước + Verifier $\rightarrow$ Implementation Plan $\rightarrow$ Direct Coding & Dual Verifier $\rightarrow$ EDA Output + Adaptive Reflection + Vòng nạp ngược `save_verified_design()`).
* **Lời thoại thuyết trình (~45s):**
  > *"Sau khi có trọng số chưng cất, nhóm hoàn thiện kiến trúc tổng thể được bản địa hóa từ Fig. 3 của bài báo Spec2RTL-Agent như trên sơ đồ.*  
  > *Ở lớp đầu vào và kế hoạch, hệ thống chạy tuần tự 4 bước kiểm chéo gồm `Spec & Port Analyzer`, `Domain & 30% Guard`, bộ truy xuất **Hybrid Vector RAG** trong `knowledge_matcher.py` và `Port & Plan Verifier` để chốt `Implementation Plan`.*  
  > *Ở lớp sinh mã và kiểm chứng EDA, mã Verilog từ `Qwen2.5-3B DPO` qua cầu nối `--use-distilled` (có fallback về `RTLGenerator`) tiếp tục qua `RTLPortEnforcer`, `Self-Checking TB`, `AST Linter`, vòng tự sửa lỗi `ModelSim` và xuất hồ sơ `Quartus II`; đặc biệt các thiết kế đạt chuẩn được `save_verified_design()` lưu ngược trở lại `hardware_db.json` để làm giàu kho tri thức RAG cho các lần chạy sau."*

---

### SLIDE 9: BẢO VỆ BIÊN & KIỂM TRA TĨNH: DOMAIN GUARD & AST LINTER
* **Tiêu đề:** Hai Lớp Lá Chắn Kỹ Thuật: Domain Guard (`spec_analyzer.py`) & AST Linter (`verilog_linter.py`)
* **Nội dung hiển thị trên slide:**
  - **Lá chắn 1 — Domain Guard & Bóc tách 3 tầng (`agent/spec_analyzer.py`):**
    * Hỗ trợ tiếng Việt có dấu & không dấu (`remove_vietnamese_accents`).
    * `check_unsupported_domain()` chặn sớm 3 miền ngoài phạm vi RTL số: `ANALOG_AMS` (op-amp, analog, bandgap...), `HIGH_SPEED_PHY` (PCIe/DDR/SerDes/USB3 PHY), và `IRRELEVANT_INPUT` (văn bản không chứa từ khóa phần cứng / không có cổng).
    * `is_30_percent_architecture()` chặn sinh nguyên khối 1-prompt cho hệ thống phức hợp `SOC_AI` (`top_soc`, `ai accelerator`, `systolic array`, `dma+relu+ai`).
    * `extract_ports()` bóc tách cổng 3 tầng: Bảng Markdown $\rightarrow$ Danh sách gạch đầu dòng/số $\rightarrow$ Văn xuôi.
  - **Lá chắn 2 — Bộ phân tích tĩnh AST Linter thuần Python (`agent/verilog_linter.py`):**
    * **Không phụ thuộc PyVerilog/C++**, `extract_module_info()` hỗ trợ cả **ANSI-2001** và **Legacy-1995**.
    * `check_dangling_pins()`: Bắt chết **`DANGLING_INPUT`** (cổng vào không tham gia biểu thức logic nào) và **`UNASSIGNED_OUTPUT`** (cổng ra không được gán).
    * `check_inferred_latches_and_races()`: Bắt **`INFERRED_LATCH`** (`case` thiếu `default:`, `if` thiếu `else` không có gán mặc định), **`BLOCKING_IN_SEQUENTIAL`** (`=` trong `posedge/negedge`), **`NONBLOCKING_IN_COMBINATIONAL`** (`<=` trong khối tổ hợp).
    * `lint_check()`: Kiểm tra thêm cân bằng `begin/end`, `case/endcase`, `module/endmodule` và `%!` trong `$display`.
* **Hình ảnh / Sơ đồ gợi ý:**
  ```mermaid
  flowchart TD
      In["Đặc tả đầu vào (.txt / .md)"] --> DG{"Domain Guard<br/>spec_analyzer.py"}
      DG -->|"ANALOG_AMS / HIGH_SPEED_PHY<br/>IRRELEVANT / SOC_AI"| Reject["Từ chối an toàn + Giải thích"]
      DG -->|"Hợp lệ (RTL số)"| Gen["Sinh RTL + RTLPortEnforcer"]
      Gen --> AST{"AST Linter (Thuần Python)<br/>verilog_linter.py"}
      AST -->|"DANGLING_INPUT / UNASSIGNED_OUTPUT<br/>INFERRED_LATCH / BLOCKING_IN_SEQUENTIAL"| Fix["Chặn & Yêu cầu sửa trước khi nạp EDA"]
      AST -->|"0 Lỗi (CLEAN)"| Sim["Đưa vào ModelSim Simulator"]
  ```
* **Lời thoại thuyết trình (~50s):**
  > *"Để hệ thống không bao giờ 'nói bừa' hay để lọt lỗi phần cứng như trước đây, nhóm xây dựng hai lớp lá chắn liên tiếp.*  
  > *Ở đầu vào, `spec_analyzer.py` kích hoạt Domain Guard hỗ trợ cả tiếng Việt có dấu và không dấu để từ chối các đề bài ngoài phạm vi RTL như mạch Analog, High-speed PHY hay văn bản phi kỹ thuật, đồng thời tách kiến trúc SoC AI lớn thay vì cố sinh nguyên khối một lần.*  
  > *Ở đầu ra của khâu sinh mã, `verilog_linter.py` đóng vai trò bộ AST Linter thuần Python hỗ trợ cả chuẩn Verilog 1995 và 2001, tự động quét sạch 3 lỗi chí mạng: chân lơ lửng (`DANGLING_INPUT`/`UNASSIGNED_OUTPUT`), chốt ẩn (`INFERRED_LATCH`) và lỗi race condition (`BLOCKING_IN_SEQUENTIAL`) trước khi đưa sang ModelSim."*

---

### SLIDE 10: VÒNG LẶP PHẢN HỒI KHÉP KÍN MODELSIM & TRỰC QUAN HÓA QUARTUS II
* **Tiêu đề:** Kiểm Chứng Khép Kín Trên ModelSim & Bàn Giao Trực Quan Trên Quartus II
* **Nội dung hiển thị trên slide:**
  - **Vòng lặp phản hồi EDA khép kín (`agent/simulator.py`, `agent/reflection_loop.py`, `agent/eda_finder.py`):**
    * `EDASimulator` tự tìm và gọi ModelSim/Icarus (`timeout=60s`), kiểm tra chặt cả lỗi biên dịch và lỗi runtime (`FAIL`, `MISMATCH`, `Failed Assertions`) — loại trừ hoàn toàn tình trạng PASS giả.
    * `ReflectionAgent` chạy tối đa `max_retries=3` vòng tự chẩn đoán và vá lỗi, kết hợp 3 cơ chế nghiên cứu: **Evidence-Driven (`arXiv:2606.28409`)** chuẩn hóa log (`normalize_error_log()`) + **15 Repair Cards tự tiến hóa** (`reflection_db.json`); **CorrectHDL (`arXiv:2511.16395`)** với 4 luật sửa cú pháp Verilog-2001 xác định (`int->integer`, duplicate `parameter`, `wire` trong `always`, guard `always @(posedge clk)`); và **VeriSegue (`arXiv:2611.38811v1`)** `extract_backward_slice()`.
    * Minh chứng thực nghiệm trên benchmark `14B`: `ReflectionAgent` khớp Repair Card `testbench_port_mismatch` cứu `alu_8bit` từ FAIL $\rightarrow$ PASS (`7/7` assertions, `44 LEs`), nâng tỷ lệ Pass từ **66.7% (16/24)** $\rightarrow$ **70.8% (17/24)** (tự động tăng `success_count` lên `2`); đồng thời vá lỗi biên dịch `reg_in_continuous_assign` cho `barrel_shifter_8bit` và `sequence_detector_1011`.
    * Nền tảng nghiên cứu **VeriPrefer** (`reports/06_VeriPrefer_ClosedLoop_Feedback.md`): Thử nghiệm fault-injection trên 50 thiết kế cho thấy cơ chế vòng lặp EDA giúp tỷ lệ pass hội tụ từ **44.0% (22/50, vòng 0)** $\rightarrow$ **92.0% (vòng 1)** $\rightarrow$ **98.0% (vòng 2)** $\rightarrow$ **100.0% (50/50, vòng 3)**.
  - **Trực quan hóa & Kiểm toán Quartus II (`bdf_generator.py`, `vwf_generator.py`, `port_auditor.py`, `synthesis_profiler.py`):**
    * Tự động tạo Project `.qpf`/`.qsf` nhắm mục tiêu FPGA **Altera Cyclone II (`EP2C35F672C6`)**, top module `sch_<TenMach>`.
    * Sinh file Symbol `.bsf`, Sơ đồ khối nguyên lý `.bdf`, và sóng `Waveform.vwf` (đọc trực tiếp chuyển trạng thái từ file `.vcd` của ModelSim).
    * `PortAuditor.audit()` đối soát toàn vẹn 4 chiều **Spec $\equiv$ RTL $\equiv$ BSF $\equiv$ BDF**; `SynthesisProfiler` gọi `quartus_map.exe` (`timeout=60s`) đọc `.map.summary` (có dự phòng `estimate_static_resources()`).
* **Hình ảnh / Sơ đồ gợi ý:**
  ```mermaid
  flowchart LR
      RTL["RTL + Testbench<br/>(Sạch AST Linter)"] --> SIM["EDASimulator<br/>ModelSim vlog/vsim (60s)"]
      SIM -->|"Lỗi / FAIL / MISMATCH"| REF["ReflectionAgent<br/>(max_retries = 3)"]
      REF --> RTL
      SIM -->|"100% Functional Pass"| Q["Quartus II Toolchain<br/>Cyclone II EP2C35F672C6"]
      Q --> OUT1["bdf_generator.py ➔ .bsf, .bdf"]
      Q --> OUT2["vwf_generator.py ➔ Waveform.vwf (từ .vcd)"]
      Q --> OUT3["port_auditor.py ➔ Đối soát 4 chiều"]
      Q --> OUT4["synthesis_profiler.py ➔ quartus_map.exe"]
  ```
* **Lời thoại thuyết trình (~50s):**
  > *"Sau khi mã Verilog vượt qua AST Linter, hệ thống không tin mù quáng vào AI mà đưa ngay sang trọng tài ModelSim qua `simulator.py`. Nếu phát hiện sai lệch assertion hoặc lỗi biên dịch, `reflection_loop.py` sẽ tự động đọc log và vá code tối đa 3 vòng lặp cho tới khi đạt 100% Functional Pass.*  
  > *Khi mô phỏng đạt chuẩn, hệ thống tự động dựng toàn bộ hồ sơ dự án Quartus II cho chip FPGA Cyclone II `EP2C35F672C6`: từ sơ đồ nguyên lý `.bdf`, dạng sóng `.vwf` trích từ `.vcd`, đến việc kiểm toán đối chiếu 4 chiều Spec-RTL-BSF-BDF và chạy `quartus_map.exe` đo đạc chính xác số Logic Elements và Flip-Flops thực tế."*

---

### SLIDE 11: KẾT QUẢ THỰC NGHIỆM & KIỂM CHỨNG HIỆN TẠI
* **Tiêu đề:** Kết Quả Thực Nghiệm Toàn Diện: 6/6 Demo (54.89s), 20/20 Robustness & 26-Task Benchmark 14B
* **Nội dung hiển thị trên slide:**
  - **1. Bảng kết quả 6 mạch Benchmark thực tế (`reports/REPORT_TUAN_2_BENCHMARK.md` & `.map.summary` Quartus II trên Cyclone II `EP2C35F672C6`):**

| ID | Tên Vi Mạch (Module) | Kiến Trúc | ModelSim Pass@1 | AST Linter | Logic Elements (LEs) | Flip-Flops (FFs) | I/O Pins | Thời Gian |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | `uart_tx_8bit` | Bộ phát UART TX 8-bit | **100% PASS** | 0 lỗi | 28 LEs (20 comb, 17 reg) | 17 FFs | 13 Pins | 26.5s |
| 2 | `button_debouncer` | Khử rung phím bấm *(Ca của Thầy)* | **100% PASS** | 0 lỗi | 6 LEs (2 comb, 6 reg) | 6 FFs | 5 Pins | 7.65s |
| 3 | `bcd_to_7seg_anode` | Giải mã BCD sang LED 7 đoạn | **100% PASS** | 0 lỗi | 7 LEs (7 comb, 0 reg) | 0 FFs | 11 Pins | 4.81s |
| 4 | `canh_bao_an_ninh_bao_chay_nha_thong_minh` | FSM cảnh báo an ninh & cháy | **100% PASS** | 0 lỗi | 4 LEs (2 comb, 4 reg) | 4 FFs | 9 Pins | 4.82s |
| 5 | `decoder_3to8` | Giải mã địa chỉ 3 sang 8 | **100% PASS** | 0 lỗi | 8 LEs (8 comb, 0 reg) | 0 FFs | 12 Pins | 6.56s |
| 6 | `digital_lock_fsm` | Khóa số điện tử mật mã FSM | **100% PASS** | 0 lỗi | 25 LEs (25 comb, 9 reg) | 9 FFs | 14 Pins | 4.55s |

  - **Tổng hợp 6 mạch benchmark:** **6/6 (100.0%) PASS** trên ModelSim và AST Linter, tổng thời gian chạy toàn trình **54.89 giây** (nâng tỷ lệ đạt chuẩn từ **~38%** lên **100%** trên bộ benchmark).
  - **2. Kết quả chạy kiểm thử xác thực trực tiếp trên hệ thống hiện tại:**
    * `python agent/test_group3_linter.py` $\rightarrow$ **5/5 PASS (100%)** (Clean Counter 4-bit, Dangling Pin `btn_in`/`btn_pressed_pulse`, Inferred Latch `case`/`if`, Race Condition `BLOCKING_IN_SEQUENTIAL`, Synthesis Profiler `bcd_to_7seg_anode.v`).
    * `python agent/test_robustness_battery.py` $\rightarrow$ **20/20 PASS (100.0%)** (`TC01_Stopwatch_7Seg` $\rightarrow$ `TC20_CRC8_Generator`) qua trích xuất cổng, `RTLGenerator` + `RTLPortEnforcer`, `VerilogLinter.sanitize_file`, tạo `.bsf`/`.bdf` và `PortAuditor.audit`.
    * Quét trực tiếp `VerilogLinter.lint_file` trên cả 6 file `src/*.v` $\rightarrow$ **6/6 PASS** (0 latches, 0 dangling pins, 0 race conditions).
  - **3. Đánh giá mở rộng 26 tác vụ `Qwen2.5-Coder-14B-Instruct (SFT + DPO)` & Testbench 5 vùng biên (`21.74s`, `reports/REPORT_14B_TESTBENCH_BENCHMARK.md`, `training/benchmark_14b_eval_results.json`):**
    * **Trích xuất & Linter:** **24/24 (100.0%)** sinh khối `module...endmodule` hợp lệ; **24/24 (100.0%)** AST Linter sạch ban đầu (`0` latch, `0` dangling, `0` race) và **23/24 (95.8%)** sạch cuối cùng (`24/24` 0-latch, `24/24` 0-race, `23/24` 0-dangling — `pulse_detector` phát sinh 1 cảnh báo `DANGLING_INPUT` sau `RTLPortEnforcer` do trích nhầm chữ `'Flip'` nhưng vẫn `PASS@1`).
    * **ModelSim & Guard:** **`Pass@1 = 16/24 (66.7%)`** $\rightarrow$ **`Final Pass = 17/24 (70.8%)`** (`alu_8bit` được `ReflectionAgent` tự vá thành công qua `testbench_port_mismatch`); **Guard an toàn `2/2 (100.0%)`** (`analog_pll_rf` $\rightarrow$ `OUT_OF_SCOPE`, `systolic_array_npu_soc` $\rightarrow$ `30%_SOC_GUARD`); **Thành công toàn pipeline `19/26 (73.1%)`**.
    * **Chỉ số Testbench 5 vùng biên (`summarize_tb_metrics()`):** Tổng **3,608 dòng** (TB **150.3 dòng/TB**), **168 kịch bản** (TB **7.0/TB**), **136 PASS / 17 FAIL** assertions, độ phủ 5 vùng biên TB **95.8%** (**22/24 TB** đạt đủ `5/5`), **24/24 (100.0%)** có Watchdog & Scoreboard.
    * **Tổng hợp Quartus FPGA (17 mạch PASS):** **15 mạch `quartus_map` CLI + 2 mạch `VerilogDB Static Structural Estimation` fallback** (`spi_master`: `112 LE / 36 FF`, `hamming_7_4_codec`: `54 LE / 16 FF`) $\rightarrow$ tổng **312 LEs**, **97 FFs** (TB **18.4 LEs**, **5.7 FFs**).

| Nhóm tác vụ (12 nhóm / 26 bài) | Số bài | Pass@1 | Final Pass | Guard Reject | Scenarios | Assertions (Pass/Fail) | Độ phủ biên TB |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Basic Digital (`half_adder`, `rca_4bit`, `dec3to8`, `pri_enc8to3`) | 4 | 4/4 (100%) | 4/4 (100%) | — | 29 | 29 / 0 | 100.0% |
| Combinational & ALU (`barrel_shifter`, `alu_8bit`, `booth_mult`, `bcd_7seg`) | 4 | 1/4 (25.0%) | 2/4 (50.0%) | — | 28 | 15 / 5 | 100.0% |
| Sequential & FSM (`cnt8`, `debouncer`, `digital_lock`, `smart_alarm`) | 4 | 3/4 (75.0%) | 3/4 (75.0%) | — | 24 | 21 / 3 | 85.0% |
| Memory (`sync_fifo`, `ram_dual_port`) | 2 | 0/2 (0.0%) | 0/2 (0.0%) | — | 14 | 0 / 7 | 100.0% |
| Peripheral & Comm (`gpio`, `uart_tx`, `spi_master`) + Security (`sbox_4bit`) | 4 | 4/4 (100%) | 4/4 (100%) | — | 29 | 29 / 0 | 100.0% |
| Clock & Error (`clk_div_even`, `parity`, `hamming_7_4`) | 3 | 2/3 (66.7%) | 2/3 (66.7%) | — | 18 | 17 / 1 | 100.0% |
| Benchmarks ngoài (`gray_cnt_4bit` VerilogEval, `pulse_det` RTLLM, `seq_1011` VeriPrefer) | 3 | 2/3 (66.7%) | 2/3 (66.7%) | — | 26 | 25 / 1 | 86.7% |
| Guard Tests (`analog_pll_rf` Analog, `systolic_array_npu_soc` 30% SoC) | 2 | — | — | 2/2 (100%) | — | — | — |
| **Tổng cộng** | **26** | **16/24 (66.7%)** | **17/24 (70.8%)** | **2/2 (100.0%)** | **168** | **136 / 17** | **95.8%** |

* **Hình ảnh / Sơ đồ gợi ý:**
  - Bảng so sánh đối chuẩn trực quan:
    * **Trước (Template cứng):** ~38% trên 100 prompt, lỗi `DANGLING_INPUT` ở `button_debouncer`.
    * **Hiện tại (3B Demo + Core Suite):** **6/6 (100%)** Benchmark (**54.89s**), **5/5** AST Linter, **20/20** Robustness Battery.
    * **Benchmark mở rộng 26 tác vụ `Qwen2.5-Coder-14B`:** **24/24** Linter ban đầu sạch, **17/24 (70.8%)** ModelSim Pass, **2/2 (100%)** Guard, **95.8%** độ phủ 5 vùng biên TB, **312 LEs / 97 FFs**.
* **Lời thoại thuyết trình (~65s):**
  > *"Đây là bảng kết quả thực nghiệm tổng hợp trên toàn bộ hệ thống hiện tại, đã được đối soát trực tiếp với file `.map.summary` từ Quartus II trên chip Cyclone II và các bộ kiểm thử.*  
  > *Trên 6 bài toán đặc tả demo thực tế (UART TX, khử rung nút bấm, giải mã 7 đoạn, cảnh báo an ninh, decoder 3-to-8 và khóa số FSM), hệ thống đạt **6/6 (100%) ModelSim Pass@1** và **0 lỗi AST Linter** trong **54.89 giây**; đồng thời `test_group3_linter.py` đạt **5/5 PASS** và `test_robustness_battery.py` đạt **20/20 PASS**.*  
  > *Để kiểm chứng năng lực tổng quát hóa sâu hơn, nhóm tiếp tục đo kiểm mô hình **Qwen2.5-Coder-14B (SFT + DPO)** trên **26 tác vụ** trong **21.74 giây**: 100% (24/24) mã RTL ban đầu sạch hoàn toàn latch, dangling pin và race condition; tỷ lệ pass ModelSim tăng từ **66.7% (16/24)** lên **70.8% (17/24)** nhờ `ReflectionAgent` tự vá thành công `alu_8bit` qua Repair Card; Guard chặn chính xác **2/2 (100%)** đề ngoài phạm vi và SoC lớn; bộ Testbench 5 vùng biên đạt độ phủ trung bình **95.8%** với **168 kịch bản** và **24/24** có Watchdog/Scoreboard; tổng hợp 17 mạch đạt chuẩn tốn tổng cộng **312 LEs** và **97 FFs**. 7 ca FAIL còn lại cũng đã được bóc tách minh bạch gồm 3 lỗi logic RTL, 3 tương tác biên `#(parameter)`/`signed`/`waddr` ở `RTLPortEnforcer`, và 1 lệch phân loại `clock_divider_even`."*

---

### SLIDE 12: DEMO TRỰC TIẾP 1 — KHẮC PHỤC TRIỆT ĐỂ `button_debouncer`
* **Tiêu đề:** Demo Trực Quan Ca Phản Biện Của Thầy: `button_debouncer` Sạch Chân Lơ Lửng
* **Nội dung hiển thị trên slide:**
  - **Đầu vào đặc tả (`specs/b.txt`):** `clk`, `rst`, `btn_in` $\rightarrow$ `btn_clean`, `btn_pressed_pulse` (lọc rung ổn định, xuất xung 1 chu kỳ `clk` khi nhấn xuống).
  - **Lệnh thực thi trực tiếp:**
    ```bash
    python agent/run_spec2rtl.py specs/b.txt --gui
    ```
  - **Minh chứng thực tế trong mã nguồn `src/button_debouncer.v`:**
    ```verilog
    shift_reg <= {shift_reg[1:0], btn_in};
    if (shift_reg == 3'b111)      btn_clean <= 1'b1;
    else if (shift_reg == 3'b000) btn_clean <= 1'b0;
    btn_pressed_pulse <= (btn_clean && !btn_clean_prev);
    ```
  - **4 điểm nghiệm thu tại chỗ:**
    1. **AST Linter:** **0 lỗi** (triệt tiêu hoàn toàn `DANGLING_INPUT: btn_in`).
    2. **ModelSim GUI & VCD (`sim/button_debouncer.vcd`):** Quan sát trực tiếp `btn_in` nảy nhiễu, `btn_clean` giữ ổn định và `btn_pressed_pulse` phát đúng 1 xung `clk`.
    3. **Quartus II Schematic & Waveform:** Mở `quartus/button_debouncer/sch_button_debouncer.bdf` và `quartus/button_debouncer/Waveform.vwf`.
    4. **Quartus Synthesis (`quartus/button_debouncer/ButtonDebouncer.map.summary`):** **6 LEs** (2 comb, 6 reg), **6 FFs**, **5 Pins** trong **7.65s**.
* **Hình ảnh / Sơ đồ gợi ý:**
  - Khung hiển thị song song (Side-by-side Demo Card): Trái là đoạn RTL `src/button_debouncer.v` tô đậm dòng `shift_reg <= {shift_reg[1:0], btn_in};`; Phải là hướng dẫn mở trực tiếp ModelSim GUI (`--gui`) và sơ đồ `quartus/button_debouncer/sch_button_debouncer.bdf` + `quartus/button_debouncer/Waveform.vwf`.
* **Lời thoại thuyết trình (~50s):**
  > *"Sau đây em xin demo trực tiếp ca kiểm thử quan trọng nhất mà Thầy từng góp ý: mạch khử rung nút bấm `button_debouncer`.*  
  > *Khi em chạy lệnh `python agent/run_spec2rtl.py specs/b.txt --gui`, hệ thống hoàn tất trọn quy trình trong khoảng 7.65 giây. Như Thầy thấy trong `src/button_debouncer.v`, ngõ vào `btn_in` đã được nạp chuẩn xác vào thanh ghi dịch 3 tầng `shift_reg <= {shift_reg[1:0], btn_in};`, AST Linter báo 0 lỗi.*  
  > *Trên cửa sổ sóng ModelSim vừa mở và file `Waveform.vwf`, khi `btn_in` dao động nhiễu, `btn_clean` chỉ chuyển trạng thái sau khi ổn định và `btn_pressed_pulse` xuất đúng 1 xung clock. Mở sơ đồ `sch_button_debouncer.bdf` trong Quartus II, toàn bộ 5 chân tín hiệu được nối dây đầy đủ, tổng hợp thực tế chỉ tốn 6 Logic Elements và 6 Flip-Flops."*

---

### SLIDE 13: DEMO TRỰC TIẾP 2 — MẠCH TỔ HỢP `bcd_to_7seg_anode`
* **Tiêu đề:** Demo Toàn Trình Mạch Tổ Hợp: `bcd_to_7seg_anode` (Spec $\rightarrow$ ModelSim $\rightarrow$ Quartus BDF)
* **Nội dung hiển thị trên slide:**
  - **Đầu vào đặc tả (`specs/c.txt`):** `[3:0] bcd` (0–9) $\rightarrow$ `[6:0] seg` (Active-low `{a,b,c,d,e,f,g}`, nếu > 9 xuất `7'b1111111`).
  - **Lệnh thực thi trực tiếp:**
    ```bash
    python agent/run_spec2rtl.py specs/c.txt --gui
    ```
  - **Kết quả kiểm chứng thực tế:**
    * **AST Linter:** 0 lỗi (`case` có nhánh `default:` đầy đủ, 0 chốt ẩn).
    * **ModelSim GUI:** Hiển thị tức thì dạng sóng giải mã từ `0` đến `9` và các giá trị `> 9`.
    * **Quartus II Schematic & Tài nguyên:** Mở `quartus/bcd_to_7seg_anode/sch_bcd_to_7seg_anode.bdf`; tổng hợp Cyclone II tốn **7 LEs** (7 comb, 0 reg), **0 FFs**, **11 Pins** trong **4.81s**.
* **Hình ảnh / Sơ đồ gợi ý:**
  - Luồng demo 3 bước: `specs/c.txt` $\rightarrow$ `ModelSim Waveform GUI (--gui)` $\rightarrow$ `quartus/bcd_to_7seg_anode/sch_bcd_to_7seg_anode.bdf`.
* **Lời thoại thuyết trình (~30s):**
  > *"Để đối chiếu thêm với mạch tổ hợp thuần túy, em xin chạy nhanh bài toán thứ hai là giải mã BCD sang LED 7 đoạn Anode chung `specs/c.txt`.*  
  > *Chỉ trong 4.81 giây, hệ thống sinh mã Verilog có đầy đủ nhánh `default` nên sạch 100% chốt ẩn, ModelSim mở ngay dạng sóng kiểm tra đủ bảng chân trị 0 đến 9 và ngoài dải, đồng thời Quartus II xuất sơ đồ `sch_bcd_to_7seg_anode.bdf` với đúng 7 Logic Elements và 0 Flip-Flops."*

---

### SLIDE 14: TỔNG KẾT ĐÓNG GÓP & HƯỚNG PHÁT TRIỂN
* **Tiêu đề:** Tổng Kết Giá Trị Đóng Góp & Định Hướng Hoàn Thiện Tiếp Theo
* **Nội dung hiển thị trên slide:**
  - **4 đóng góp cốt lõi của đồ án CE118:**
    1. **Quy trình Chưng cất Tri thức bài bản & minh bạch:** Triển khai Local–Cloud 3-Oracle từ 6 nguồn + augmentation + VeriPrefer/RTLLM $\rightarrow$ tích lũy **1,637 mẫu Teacher CoT**, **2,724 mẫu SFT**, **1,794 cặp Teacher DPO / 2,881 cặp DPO hợp nhất**, huấn luyện **Qwen2.5-Coder 3B & 14B** (SFT `14B`: `1.44 -> 0.45`; DPO checkpoint/resume trên Colab **0 VNĐ**) $\rightarrow$ chạy **offline bảo mật IP**.
    2. **Kiểm soát lỗi phần cứng & Testbench chuẩn công nghiệp:** Kết hợp **Domain/30% Guard** (`spec_analyzer.py`), **RTLPortEnforcer** (`rtl_generator.py`), **AST Linter thuần Python** (`verilog_linter.py`) và **Testbench 5 vùng biên VeriSegue** (`tb_generator.py`, `summarize_tb_metrics()`).
    3. **Trọng tài EDA khép kín & Tự tiến hóa:** Vòng lặp `ModelSim` + `ReflectionAgent` kết hợp **15 Repair Cards tự tiến hóa** (Evidence-Driven), **4 luật sửa Verilog-2001** (CorrectHDL) và **Backward RTL Slicing** (VeriSegue), kết nối thẳng sang **Quartus II** (`.bdf`, `.vwf`, `PortAuditor`, `SynthesisProfiler` trên Cyclone II).
    4. **Thực nghiệm kiểm chứng toàn diện:** **6/6** Benchmark tuần 2 (**54.89s**), **5/5** AST Linter, **20/20** Robustness Battery, giải quyết dứt điểm ca lỗi `button_debouncer`; trên benchmark mở rộng **26 tác vụ `14B`** (`21.74s`) đạt **24/24 (100%)** Linter ban đầu sạch, **17/24 (70.8%)** Final Pass, **2/2 (100%)** Guard, **95.8%** phủ 5 vùng biên TB (`168` kịch bản), và **312 LEs / 97 FFs**.
  - **Hướng phát triển tiếp theo (Phiên bản V2):**
    * Nâng cấp `RTLPortEnforcer` hỗ trợ đầy đủ `#(parameter ...)` (`sync_fifo`) và từ khóa `signed` (`booth_multiplier_8bit`); tinh chỉnh `SpecAnalyzer` chống sót cổng (`waddr`, `clk`), lọc nhiễu tên cổng (`'Flip'`), và tách nhánh `clock_divider`.
    * Phủ đủ `5/5` vùng biên cho các TB FSM chuyên biệt (`digital_lock_fsm`, `sequence_detector_1011`) và mở rộng phân rã đa khối cho 30% kiến trúc SoC/AI.
* **Hình ảnh / Sơ đồ gợi ý:**
  - 4 thẻ tóm tắt (Summary Pillars): `1,637 CoT | 2,881 DPO (3B & 14B)` | `VeriSegue + CorrectHDL + 15 Cards` | `6/6 Demo & 20/20 Robustness` | `14B 26-Task: 70.8% RTL & 2/2 Guard`.
* **Lời thoại thuyết trình (~45s):**
  > *"Tóm lại, qua Đồ án 3 này, nhóm không chỉ dừng lại ở một công cụ viết code Verilog tự động, mà đã xây dựng hoàn chỉnh chuỗi kỹ thuật từ gốc đến ngọn: từ khâu chưng cất dữ liệu bằng Local–Cloud 3-Oracle, huấn luyện SFT và DPO trên cả 3B và 14B, đến tích hợp các cơ chế nghiên cứu mới như Testbench 5 vùng biên, luật sửa cú pháp CorrectHDL, kho Repair Card tự tiến hóa và Backward RTL Slicing.*  
  > *Kết quả **6/6** mạch demo trong **54.89 giây**, **5/5** AST Linter, **20/20** Robustness Battery cùng đánh giá mở rộng **26 tác vụ trên mô hình 14B** (**70.8% RTL Pass**, **2/2 Guard**, **95.8% độ phủ 5 vùng biên TB**, **312 LEs / 97 FFs**) đã chứng minh hiệu quả thực tế của hệ thống và chỉ ra lộ trình V2 rõ ràng. Em xin chân thành cảm ơn TS. Nguyễn Văn Tình đã định hướng rất sát sao và kính mong nhận được nhận xét, câu hỏi phản biện từ Thầy ạ."*

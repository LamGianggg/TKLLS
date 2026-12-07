# ĐỒ ÁN 3: HỆ THỐNG SPEC2RTL & PROMPT2SILICON
## Tác Tử AI Tự Động Hóa Thiết Kế và Kiểm Thử Vi Mạch Số Từ Đặc Tả Ngôn Ngữ Tự Nhiên

---

## 1. Tổng Quan & Bản Chất Dự Án (Executive Summary)

**Spec2RTL & Prompt2Silicon** là một hệ thống **Kỹ sư vi mạch ảo (Autonomous EDA Agent)**, có khả năng chuyển hóa các yêu cầu bài toán thiết kế phần cứng viết bằng ngôn ngữ tự nhiên (Tiếng Việt hoặc Tiếng Anh) thành:
1. **Mã nguồn phần cứng Verilog synthesizable** (`src/*.v`) đạt chuẩn công nghiệp IEEE 1364-2001.
2. **Bộ Testbench tự kiểm tra (Self-checking Testbench)** (`sim/tb_*.v`) với Verification Scoreboard.
3. **Mô phỏng EDA tự động trên ModelSim**: Khép kín vòng lặp phản xạ (Closed-Loop Reflection Loop) để bắt log lỗi và tự sửa mã nguồn cho tới khi đạt **100% Functional Pass**.
4. **Tự động sinh toàn bộ tài nguyên Altera Quartus II**: Khởi tạo Project (`.qpf`, `.qsf`), Khối linh kiện (`.bsf`), Sơ đồ nguyên lý nối dây Schematic (`.bdf`), và Dạng sóng Vector Waveform (`.vwf`) tương thích hoàn toàn với Quartus II 13.0sp1.

> **Điểm nhấn nâng cấp mới nhất (3 bài báo nghiên cứu + Đánh giá 26 tác vụ `Qwen2.5-Coder-14B`):**
> * **Tích hợp 3 công trình nghiên cứu:** **VeriSegue** (`arXiv:2611.38811v1`: Local–Cloud 3-Oracle, Testbench phân vùng biên **5-region**, Backward RTL Slicing), **CorrectHDL** (`arXiv:2511.16395`: 4 luật sửa cú pháp Verilog-2001 xác định), và **Evidence-Driven LLM Agent** (`arXiv:2606.28409`: chuẩn hóa log lỗi & kho **15 repair cards** tự tiến hóa `reflection_db.json`).
> * **Kết quả đánh giá 26 tác vụ `Qwen2.5-Coder-14B-Instruct (SFT + DPO)` (`21.74s`):** Trích xuất hợp lệ **`24/24 (100.0%)`**, AST Linter sạch ban đầu **`24/24 (100.0%)`** (`0` latch, `0` dangling, `0` race) và cuối cùng **`23/24 (95.8%)`**; ModelSim **`Pass@1 = 16/24 (66.7%)`** $\to$ **`Final Pass = 17/24 (70.8%)`** sau Reflection (`alu_8bit` tự vá thành công); Guard an toàn **`2/2 (100.0%)`** (`OUT_OF_SCOPE` + `30%_SOC_GUARD`); Thành công toàn pipeline **`19/26 (73.1%)`**.
> * **Testbench 5 vùng biên & Tổng hợp FPGA:** Sinh tự động **`3,608` dòng TB** (TB **`150.3`** dòng/TB), **`168`** kịch bản, **`136 PASS / 17 FAIL`** assertions, độ phủ 5 vùng biên TB **`95.8%`** (**`22/24`** TB đủ `5/5`), **`24/24`** tích hợp Watchdog & Scoreboard; tổng hợp **17 mạch PASS** (**15** `quartus_map` CLI + **2** Static fallback) đạt tổng **`312 LEs` / `97 FFs`** (TB **`18.4 LEs` / `5.7 FFs`**). Chi tiết tại [`reports/REPORT_14B_TESTBENCH_BENCHMARK.md`](reports/REPORT_14B_TESTBENCH_BENCHMARK.md).

---

## 2. Kiến Trúc Hoạt Động & Workflow Chi Tiết (Spec2RTL-Agent Fig. 3 Adapted)

![Kiến trúc hệ thống Spec2RTL & Prompt2Silicon (Bản địa hóa từ Spec2RTL-Agent Fig. 3)](docs/images/spec2rtl_fig3_adapted.png)

> *Nguyên tắc cốt lõi: **AI chịu trách nhiệm suy luận và viết mã Verilog, còn các công cụ phần cứng thật (`AST Linter`, `ModelSim`, `Quartus II`) làm trọng tài chấm bài và ép chuẩn.** Hệ thống chia thành **2 vòng chạy**: vòng chạy trực tuyến cho từng đề bài (Cụm 1 $\to$ `Implementation Plan` $\to$ Cụm 2 $\leftrightarrow$ Cụm 3 $\to$ Cụm 4) và vòng chưng cất ngoại tuyến chuẩn bị trọng số AI (Cụm 5).*

### 2.1. Đầu vào: `Đặc tả (Spec)` (Hộp vàng cam bên trái)
* Tiếp nhận file đặc tả mạch số (`.txt` / `.md` trong `specs/`, hoặc trích từ `docs/100_Prompt_Thiet_Ke_Mach.pdf`), hỗ trợ cả **Tiếng Việt có dấu / không dấu** lẫn **Tiếng Anh** (dạng bảng Markdown, gạch đầu dòng hoặc văn xuôi).
* Ba mũi tên xanh đẩy nguyên văn đặc tả song song vào 3 bước phân tích đầu tiên trong **Cụm 1**.
* **Code thực thi:** [`SpecAnalyzer.__init__()`](agent/spec_analyzer.py#L58) (nạp & giải quyết đường dẫn spec) $\leftarrow$ gọi từ [`run_single_spec()`](agent/run_spec2rtl.py#L182).

### 2.2. Cụm 1 — `1. Iterative Understanding & Planning` *(Hiểu đặc tả & Lập kế hoạch)* (`agent/spec_analyzer.py`, `agent/knowledge_matcher.py`)
Cụm này chạy tuần tự từ trên xuống qua **4 hộp kiểm chéo** để khóa chặt hợp đồng chân cắm và loại bỏ đề bài sai miền trước khi sinh code:
1. **`Spec & Port Analyzer` *(Phân tích đặc tả & Cổng I/O)* (`spec_analyzer.py`):**
   * Chuẩn hóa tiếng Việt không dấu (`remove_vietnamese_accents()`), bóc tên module (`extract_module_name()`), và trích danh sách cổng `input`/`output`/`inout` + độ rộng bus `[N-1:0]` theo **3 tầng ưu tiên** (`extract_ports()`: Bảng Markdown $\to$ Danh sách $\to$ Văn xuôi).
   * **Code thực thi:** [`agent/spec_analyzer.py`](agent/spec_analyzer.py#L18) (`remove_vietnamese_accents()` `L18`, `extract_module_name()` `L93`, `extract_ports()` `L316`).
2. **`Domain & 30% Guard` *(Lá chắn miền & Giới hạn kiến trúc 70/30 — nhánh `Guard Từ Chối -> REJECT / FAIL`)*:**
   * **Trạng thái dừng `REJECTED (OUT OF SCOPE)`:** Chặn sớm và giải thích lý do nếu đề thuộc mạch tương tự (`ANALOG_AMS`: `op-amp`, `analog`, `bandgap`, `analog pll`), khối vật lý cao tần (`HIGH_SPEED_PHY`: `pcie/ddr4/ddr5/serdes/usb3 phy`), hoặc văn bản không liên quan phần cứng (`IRRELEVANT_INPUT`).
   * **Trạng thái dừng `REJECTED (ARCHITECTURAL BOUNDARY)`:** Chặn sinh nguyên khối 1-prompt đối với **30% hệ thống lõi phức hợp** (`SOC_AI`, `top_soc`, `systolic array processor`, `ai accelerator core`, `npu_core`, `dma+relu+ai`), yêu cầu tách nhỏ thành từng khối phổ thông độc lập.
   * Nếu vượt qua 2 cửa này, bài toán thuộc **70% khối hạ tầng phổ thông** (Counter, Timer, UART/SPI/I2C, FIFO, ALU, Decoder, PWM, FSM…) và đi tiếp xuống bước 3.
   * **Code thực thi:** [`check_unsupported_domain()`](agent/spec_analyzer.py#L179), [`is_30_percent_architecture()`](agent/spec_analyzer.py#L146), [`classify_system()`](agent/spec_analyzer.py#L241); kiểm tra dừng sớm tại [`agent/run_spec2rtl.py`](agent/run_spec2rtl.py#L237).
3. **`Hybrid RAG Retrieval (DB)` *(Truy xuất tri thức lai)* (`knowledge_matcher.py`):**
   * Tra cứu thiết kế tham khảo trên kho tri thức gồm **`hardware_db.json` (711 mẫu sạch)** + **`1,637 mẫu Teacher CoT`** nạp trong RAM từ **`dataset_teacher_distilled.json`**.
   * Dùng **RRF (Reciprocal Rank Fusion)** trộn 4 tín hiệu song song: từ điển `KHAI_NIEM_PHAN_CUNG` + **BM25** (khóa chặt tên giao thức, bit-width) + **Character 3-gram Jaccard** + **Semantic Vector** (tự động chọn `fastembed` ONNX CPU $\to$ cache `hardware_embeddings.npz` + `gemini-embedding-001` $\to$ fallback offline `TfidfVectorizer + TruncatedSVD`).
   * Xuất 2 nhánh: (a) đưa mức độ khớp (`EXACT` $\ge 0.70$, `SIMILAR` $\ge 0.35$, `CUSTOM` $< 0.35$) xuống hộp 4, và (b) **mũi tên đứt `RAG`** gọi `format_rag_context(spec_text, top_k=2)` (ngưỡng $\ge 0.28$, tối đa `45` dòng/mẫu) gửi sang `Qwen2.5-Coder DPO` (`3B` / `14B`).
   * **Code thực thi:** [`_khoi_tao_vector_backend()`](agent/knowledge_matcher.py#L693), [`_cham_diem_hybrid()`](agent/knowledge_matcher.py#L1281), [`search_by_mode()`](agent/knowledge_matcher.py#L1419), [`search()`](agent/knowledge_matcher.py#L1475), [`format_rag_context()`](agent/knowledge_matcher.py#L1490); nạp vào prompt tại [`models/run_inference.py`](models/run_inference.py#L93-L102).
4. **`Port & Plan Verifier` *(Kiểm chéo cổng & Lập kế hoạch)* (kiểm chéo $\uparrow\downarrow$ với Hộp 3):**
   * Đối soát lại **Port Contract** với phân loại mạch và kết quả RAG để chốt chiến lược sinh mã (`VENDING`/`ELEVATOR`/`TRAFFIC`, luồng AI `--use-distilled`, hoặc `RTLGenerator`), rồi đẩy qua mũi tên **`Impl. Plan`**.
   * **Code thực thi:** [`agent/run_spec2rtl.py`](agent/run_spec2rtl.py#L229) (`classify_system()`, `BangMachMau`, và rẽ nhánh cho mọi mạch 70%).

### 2.3. Thanh giữa trên — `Implementation Plan (Kế hoạch Thiết kế Trực tiếp)`
Thay thế hoàn toàn tầng `Sub-Func C++ / HLS` của bài báo gốc bằng **4 gói kế hoạch chốt cứng** đi thẳng xuống Verilog-2001:
1. **`1. Port Contract` *(Hợp đồng cổng)*:** Tên module và danh sách cổng/bit-width bất biến từ Cụm 1 ([`extract_module_name()`](agent/spec_analyzer.py#L93) & [`extract_ports()`](agent/spec_analyzer.py#L316)).
2. **`2. RAG Top-K Context` *(Ngữ cảnh tham khảo RAG)*:** Tối đa 2 mẫu Verilog tham khảo gần nhất ([`format_rag_context()`](agent/knowledge_matcher.py#L1490)).
3. **`3. RTL Gen Strategy` *(Chiến lược sinh RTL)*:** Chọn `Qwen2.5-Coder DPO` (`3B` / `14B`, tự nhận diện theo `adapter_config.json` khi bật `--use-distilled`) hoặc `RTLGenerator` ([`run_single_spec()`](agent/run_spec2rtl.py#L295)).
4. **`4. Self-Check TB Spec` *(Đặc tả Testbench tự kiểm)*:** Kịch bản Testbench tự chấm điểm đa vùng biên 5-region theo đúng họ mạch 70% ([`generate_tb_from_spec()`](agent/tb_generator.py#L488-L516)) kèm báo cáo metrics (`summarize_tb_metrics()`).
*(Mũi tên xám đi thẳng xuống Cụm 2 để khóa chặt hợp đồng thiết kế trong suốt quá trình sinh mã và kiểm chứng.)*

### 2.4. Cụm 2 — `2. Direct RTL Coding & Dual-Verifier Harness` *(Sinh mã RTL & Kiểm chứng 3-Oracle Local-Cloud)*
* **Hàng trên (Sinh mã & Ép chuẩn):**
  1. **`Qwen2.5-Coder DPO (3B / 14B)` (`models/run_inference.py`):** Khi bật `--use-distilled`, gọi `generate_verilog(use_rag=True)` (ưu tiên `.gguf` qua `llama_cpp` $\to$ PyTorch LoRA; tự động nhận diện mô hình nền `14B` / `7B` / `3B` / `1.5B` / `0.5B` từ `adapter_config.json`, mặc định `models/qwen2.5_3b_verilog_dpo` và hỗ trợ `models/qwen2.5_14b_verilog_dpo`). Nếu chưa bật cờ, chưa có trọng số trong `models/`, hoặc output AI chưa có `module ... endmodule` hợp lệ (`_extract_verilog_code()`), hệ thống kích hoạt **trạng thái `FALLBACK`** chuyển êm về `RTLGenerator.generate_from_spec()`.
     * **Code thực thi:** [`generate_verilog()`](models/run_inference.py#L49) (nhận diện kích thước mô hình `L177-L189`), [`_fallback_rtl_generator()`](models/run_inference.py#L19); điều phối `--use-distilled` tại [`agent/run_spec2rtl.py`](agent/run_spec2rtl.py#L163) (`_extract_verilog_code()` `L163`, `if DungAiChinh:` `L295`).
  2. **`RTLPortEnforcer` *(Ép khớp cổng RTL)* (`agent/rtl_generator.py`):** Đối chiếu với `Port Contract`, ép lại header `module ... (...);` khớp **100%** tên, hướng và độ rộng bit (nối nội bộ cổng thừa hoặc gán mặc định nếu thiếu).
     * **Code thực thi:** [`RTLPortEnforcer.enforce()`](agent/rtl_generator.py#L22) & [`RTLGenerator.generate_from_spec()`](agent/rtl_generator.py#L120).
  3. **`Self-Check TB (70%)` — Boundary-Diversified 5-Region & Metrics Reporting (`agent/tb_generator.py`):** Kế thừa kỹ thuật **Boundary-Diversified Batching** từ **VeriSegue** (`arXiv:2611.38811v1`, Section III-C.4), `TBGenerator` (`L15-L3670`) đọc cổng thật của RTL để sinh `sim/tb_<tên_mạch>.v` chuẩn IEEE 1364-2001 với chuỗi reset an toàn, **Verification Scoreboard**, Watchdog timeout, và kiểm thử phủ đủ **5 vùng biên (`BOUNDARY_REGIONS`, `L22-L28`)**:
     * `zero_min` (zero / giá trị cực tiểu), `interior` (giá trị nội vùng), `mode_contrast` (đối chứng chế độ / hướng / dấu), `upper_max` (bão hòa / giá trị cực đại), và `signed_edge` (biên có dấu / tràn bit / wrap-around).
     * Áp dụng đồng bộ trên **15 bộ sinh chuyên biệt 70%** (`generate_counter_tb`, `generate_fifo_tb`, `generate_shift_reg_tb`, `generate_mux_tb`, `generate_priority_encoder_tb`, `generate_adder_tb`, `generate_subtractor_tb`, `generate_multiplier_tb`, `generate_comparator_tb`, `generate_pwm_tb`, `generate_timer_tb`, `generate_handshake_tb`, `generate_alu_tb`, `generate_gray_counter_tb`, `generate_decoder_tb`) và nhánh fallback 7 kịch bản `generate_generic_tb()` (`L3159-L3340`).
     * **Báo cáo Metrics Testbench:** Helper [`TBGenerator.summarize_tb_metrics(tb_path, sim_log="")`](agent/tb_generator.py#L284-L391) (cũng tự động cập nhật `self.last_tb_metrics` trong `generate_tb_from_spec()`) trả về bảng chỉ số chuẩn hóa gồm `lines`, `scenario_count`, `boundary_regions_covered`, `boundary_region_count`, `boundary_coverage_pct`, `passed_assertions`, `failed_assertions`, `has_watchdog`, `has_scoreboard`, `tb_name`, `tb_path`.
     * **Code thực thi:** [`BOUNDARY_REGIONS`](agent/tb_generator.py#L22-L28), [`_format_verilog_literal()`](agent/tb_generator.py#L222-L228), [`_boundary_value()`](agent/tb_generator.py#L231-L270), [`_boundary_comment()`](agent/tb_generator.py#L273-L277), [`get_boundary_regions()`](agent/tb_generator.py#L280-L282), [`summarize_tb_metrics()`](agent/tb_generator.py#L284-L391), [`generate_tb_from_spec()`](agent/tb_generator.py#L488-L516), [`_dispatch_tb_from_spec()`](agent/tb_generator.py#L518-L638), [`generate_generic_tb()`](agent/tb_generator.py#L3159-L3340).
* **Hàng dưới (Kiểm chứng 3-Oracle Local–Cloud theo VeriSegue `arXiv:2611.38811v1`):**
  1. **`Oracle 1: Port Contract & AST Static Linter` (`agent/spec_analyzer.py`, `agent/verilog_linter.py`):** Chuẩn hóa `$display("%!")` và dấu phẩy thừa (`sanitize_file()`), kiểm tra khớp cổng với đặc tả, cân bằng `begin/end`, `case/endcase`, `module/endmodule`, và quét sạch **3 lỗi phần cứng chí mạng**: `DANGLING_INPUT` / `UNASSIGNED_OUTPUT`, `INFERRED_LATCH`, `BLOCKING_IN_SEQUENTIAL` / `NONBLOCKING_IN_COMBINATIONAL`.
     * **Code thực thi:** [`sanitize_verilog_code()`](agent/verilog_linter.py#L24), [`extract_module_info()`](agent/verilog_linter.py#L75), [`check_dangling_pins()`](agent/verilog_linter.py#L126), [`check_inferred_latches_and_races()`](agent/verilog_linter.py#L166), [`lint_check()`](agent/verilog_linter.py#L225), [`lint_file()`](agent/verilog_linter.py#L285); chạy tại [`agent/run_spec2rtl.py`](agent/run_spec2rtl.py#L360).
  2. **`Oracle 2 & 3: ModelSim Compile (`vlog`) & Behavioral Simulation (`vsim`)` (`agent/simulator.py`):** Biên dịch bằng `vlog.exe` (tương ứng cổng biên dịch $\mathcal{O}_{\text{cc}}$) và mô phỏng batch với Testbench tự kiểm (`vsim.exe -c -do "run -all; quit"`, fallback `iverilog`/`vvp`), đối chiếu kết quả Golden Reference trong Scoreboard ($\mathcal{O}_{\text{ref}}, \mathcal{O}_{\text{rtl}}$). Khi kết hợp với Cloud Teacher / Colab SFT-DPO ở Cụm 5 (`verify_with_truth_oracle()`), hệ thống vận hành theo mô hình **Local–Cloud 3-Oracle** giữ RTL & log kiểm chứng hoàn toàn cục bộ.
     * **`PASS 100%` (Mũi tên xanh lên Cụm 4):** Kết thúc sạch (`$finish` hoặc `[SUCCESS]`/`PASSED`) và 0 lỗi (`** Error:`, `[FAIL]`, `MISMATCH`, `TIMEOUT`).
     * **`FAIL` (Mũi tên đỏ sang Cụm 3):** Lỗi biên dịch `stage="compile"`, timeout 60s, hoặc assertion báo `[FAIL]`.
     * **Code thực thi:** [`run_flow()`](agent/simulator.py#L229), [`run_modelsim_flow()`](agent/simulator.py#L133), [`run_iverilog_flow()`](agent/simulator.py#L35).

### 2.5. Cụm 3 — `3. Adaptive Reflection (Max 3 vòng)` *(Evidence-Driven Repair Pool + CorrectHDL Rules + VeriSegue Backward Slicing)* (`agent/reflection_loop.py`)
Khi ModelSim báo `FAIL`, `ReflectionAgent` tự chẩn đoán và sửa lỗi tối đa **`max_retries = 3` vòng**, kết hợp cơ chế từ cả 3 bài báo nghiên cứu:
1. **`Normalized Log Diagnosis & Backward RTL Slicing` (`diagnose_error()` `L535`):**
   * **Evidence-Driven (`arXiv:2606.28409`):** Chuẩn hóa log lỗi ModelSim/Icarus về dạng chữ ký độc lập đường dẫn/số dòng qua [`normalize_error_log()`](agent/reflection_loop.py#L352) và [`extract_error_signature()`](agent/reflection_loop.py#L397) để phân loại chính xác lỗi (`compile`, `TIMEOUT`, `MISMATCH`/`FAIL`).
   * **VeriSegue Backward RTL Slicing (`arXiv:2611.38811v1`):** Trích xuất lát cắt RTL ngược phụ thuộc xung quanh dòng hoặc tín hiệu gây lỗi qua [`extract_backward_slice(rtl_code, target_signal_or_line, max_hops=3)`](agent/reflection_loop.py#L189) (gắn vào trường `backward_slice` của kết quả `diagnose_error()`), giúp thu gọn ngữ cảnh RTL cho chẩn đoán và prompt sửa lỗi.
2. **`Self-Evolving Repair-Card Pool` (`knowledge_base/reflection_db.json` — Evidence-Driven `arXiv:2606.28409`):**
   * Kho [`knowledge_base/reflection_db.json`](knowledge_base/reflection_db.json) được mở rộng lên **15 thẻ sửa lỗi (repair cards)** (6 thẻ nền + 9 luật hành động thực thi có `normalized_signature`, `repair_action`, `source`, `verified`, `success_count`).
   * Trong [`apply_auto_repair()`](agent/reflection_loop.py#L1079), tác tử nạp và khớp thẻ qua [`load_repair_cards()`](agent/reflection_loop.py#L414) và [`match_repair_cards()`](agent/reflection_loop.py#L437) để điều phối hành động vá phù hợp.
   * Khi mô phỏng đạt `PASS` trong [`execute_closed_loop_flow()`](agent/reflection_loop.py#L1152), sửa chữa đã xác minh được tự động ghi nhận ngược lại (chống trùng lặp, tăng `success_count`) vào `reflection_db.json` qua [`record_verified_repair()`](agent/reflection_loop.py#L472) & [`save_repair_cards()`](agent/reflection_loop.py#L425).
3. **`CorrectHDL Deterministic Verilog-2001 Syntax Repair Rules` (`arXiv:2511.16395`):**
   Bên cạnh việc vá tên instance lệch, làm sạch `$display("%!")` (`VerilogLinter.sanitize_verilog_code()`), tái tạo TB khi lệch cổng, và xử lý `assign` trên `reg`, hệ thống bổ sung **4 luật sửa cú pháp Verilog-2001 xác định (deterministic)**:
   * [`_repair_int_to_integer()`](agent/reflection_loop.py#L717): chuyển khai báo kiểu SystemVerilog `int` về `integer` chuẩn Verilog-2001.
   * [`_repair_duplicate_param_decl()`](agent/reflection_loop.py#L772): loại bỏ khai báo `parameter` trùng lặp bên trong thân module khi tham số đã nằm trong `#(...)`.
   * [`_repair_wire_to_reg_in_always()`](agent/reflection_loop.py#L855): sửa lỗi `Illegal reference to net` khi tín hiệu `wire` bị gán bên trong khối `always`.
   * [`_repair_guard_undefined_clk()`](agent/reflection_loop.py#L988): chuyển khối tổ hợp bị viết nhầm `always @(posedge clk)` (khi module không có cổng `clk`) thành `always @(*)`, đồng thời chèn guard/báo cáo cho khối tuần tự có reset/feedback.
4. Mũi tên **`Tự vá RTL/TB`** đưa file vừa sửa quay lại Cụm 2 để mô phỏng lại (`execute_closed_loop_flow()` gọi từ [`agent/run_spec2rtl.py`](agent/run_spec2rtl.py#L372)); nếu hết 3 vòng vẫn lỗi sẽ chuyển nhánh `THẤT BẠI` tại [`agent/run_spec2rtl.py`](agent/run_spec2rtl.py#L447).

### 2.6. Cụm 4 — `4. EDA Synthesis & Visual Output` *(Tổng hợp FPGA & Xuất sơ đồ trực quan)* & Vòng nạp ngược DB
Mạch đạt **`PASS 100%`** được đóng gói thành hồ sơ FPGA hoàn chỉnh:
1. **`Port & Cyclone II` *(Kiểm toán cổng & Tổng hợp FPGA Cyclone II)*:** Gọi `quartus_map.exe` tổng hợp thật lên **Altera Cyclone II** đọc `LEs`, `FFs`, `Pins` từ `.map.summary` qua [`parse_quartus_map_summary()`](agent/synthesis_profiler.py#L17) & [`profile_module()`](agent/synthesis_profiler.py#L121); kiểm toán chân tín hiệu **4 chiều** ($\text{Spec} \equiv \text{RTL} \equiv \text{BSF} \equiv \text{BDF}$) qua [`PortAuditor.audit()`](agent/port_auditor.py#L18) (gọi tại [`agent/run_spec2rtl.py`](agent/run_spec2rtl.py#L395-L410)).
2. **`BDF & VWF Gen` *(Sinh sơ đồ nguyên lý & Dạng sóng)*:** Sinh Project Quartus (`.qpf`, `.qsf`), Symbol (`.bsf`), Schematic (`.bdf`), và Vector Waveform (`.vwf`) qua [`setup_quartus_and_bdf()`](agent/run_spec2rtl.py#L61), [`generate_bdf()`](agent/bdf_generator.py#L140), [`generate_vwf_from_rtl()`](agent/vwf_generator.py#L152) (gọi tại [`agent/run_spec2rtl.py`](agent/run_spec2rtl.py#L384)).
3. **Vòng nạp ngược DB (mũi tên đứt xanh dương vòng ngoài cùng):** Khi mô phỏng đạt `passed is True` **và** qua sạch `VerilogLinter.lint_file()`, [`run_spec2rtl.py`](agent/run_spec2rtl.py#L423) gọi [`save_verified_design()`](agent/knowledge_matcher.py#L1541) (lọc bỏ prefix rác `test_`, `tc`, `web_spec_`, `custom_hw_module`, chống trùng tên & trùng hash **MD5**) để nạp ngược vào `knowledge_base/hardware_db.json` cho Cụm 1.

### 2.7. Cụm 5 — `5. Chưng cất Tri thức Offline & Nạp Trọng Số Student (3B / 7B / 14B)` (`training/`)
Pipeline chuẩn bị trọng số AI ngoại tuyến theo mô hình **Local–Cloud 3-Oracle**:
1. **`Nguồn Dữ liệu Gốc`:** **VerilogDB** (`Rohan-code/Verilog_DB_read`, `40.755` mẫu gốc $\to$ lọc `1.585` đề sạch) + **100 Prompts CE118** (+ benchmarks/specs), trích xuất bởi [`extract_prompts_from_pdf()`](training/distill_teacher_cot.py#L87), [`extract_extra_specs()`](training/distill_teacher_cot.py#L153) & [`verilogdb_sampler.py`](training/verilogdb_sampler.py).
2. **`Gemini Teacher (API)`:** `gemini-3.5-flash-lite` / `gemini-3.1-flash-lite` sinh suy luận CoT từng mạch + mã Verilog-2001 qua [`call_gemini_teacher()`](training/distill_teacher_cot.py#L192).
3. **`Truth Oracle 3 tầng (Local–Cloud 3-Oracle)`:** Lọc qua `SpecAnalyzer` (cổng I/O) + `AST Linter` + `ModelSim vlog.exe` (kèm tùy chọn mô phỏng `vsim.exe`) trong [`verify_with_truth_oracle()`](training/distill_teacher_cot.py#L290) và đóng gói bằng [`merge_and_export()`](training/distill_teacher_cot.py#L435) (tập hiện tại trên repo đạt **`1,637` mẫu Teacher CoT**, **`2,724` mẫu SFT**, **`1,794` cặp Teacher DPO** / **`2,881` cặp DPO hợp nhất**); các ca lần 1 lỗi được gửi cho Teacher tự sửa để thu **`157` cặp DPO thật**.
4. **`Train Colab SFT & DPO (Hỗ trợ Qwen2.5-Coder 3B / 7B / 14B)`:**
   * **SFT LoRA (`r=16`, `lora_alpha=16`):** [`train_spec2rtl_qwen3b_colab.ipynb`](training/train_spec2rtl_qwen3b_colab.ipynb) hỗ trợ chọn `MODEL_SIZE` (`"0.5B"`, `"1.5B"`, `"3B"`, `"7B"`, mặc định **`"14B"`** dùng `unsloth/Qwen2.5-Coder-14B-Instruct-bnb-4bit`, tự điều chỉnh `max_seq_length=1536`, `bs=1x8` khi VRAM GPU $< 20$ GB trên Colab T4). Trên **`Qwen2.5-Coder-14B`**, loss SFT hội tụ **`1.44 -> 0.45`** qua 200 bước ([`models/sft_loss_convergence.png`](models/sft_loss_convergence.png)); bản `3B` đạt `1.61 -> 0.56`.
   * **DPO Alignment + Checkpoint/Resume:** [`train_spec2rtl_qwen3b_dpo_colab.ipynb`](training/train_spec2rtl_qwen3b_dpo_colab.ipynb) (mặc định `MODEL_SIZE = "14B"`, `beta = 0.1`, `lr = 5e-6`) tự động mount Google Drive (`USE_GDRIVE_CHECKPOINT = True`, `DRIVE_CKPT_DIR = "/content/drive/MyDrive/dpo_14b_ckpt"`), lưu checkpoint mỗi **40 steps** (`save_steps = 40`, `save_total_limit = 2`) và tự động khôi phục từ checkpoint (`resume_from_checkpoint=has_ckpt`) khi Colab ngắt kết nối. Trên `14B`, biểu đồ DPO loss hội tụ xuống vùng `~0.09` trước khi tiếp tục sau resume ([`docs/dpo_loss_convergence_14b.png`](docs/dpo_loss_convergence_14b.png)); bản `3B` đạt `0.687 -> 0.07–0.13`.
   * **Đóng gói & Benchmark 14B:** Notebook kiểm tra RAM an toàn (`>= 32 GB` cho `14B`) trước khi xuất GGUF `q4_k_m`, xuất adapter vào [`models/qwen2.5_14b_verilog_dpo/`](models/qwen2.5_14b_verilog_dpo/) (và `models/qwen2.5_3b_verilog_dpo/`), kèm bộ [`training/benchmark_14b_prompts.json`](training/benchmark_14b_prompts.json) gồm **26 bài benchmark** bao quát 9 họ mạch + Guard.

### 2.8. Bảng tóm tắt 6 trạng thái kết thúc của một lượt chạy

| Trạng thái kết thúc | Nơi phát sinh | Ý nghĩa & Hành động |
| :--- | :--- | :--- |
| **`REJECT / FAIL` (`OUT OF SCOPE`)** | Cụm 1 (`Domain Guard` $\to$ nhánh `Guard Từ Chối`) | Đề là Analog / High-Speed PHY / văn bản phi kỹ thuật $\to$ từ chối an toàn ngay tại Cụm 1. |
| **`REJECT / FAIL` (`ARCHITECTURAL BOUNDARY`)** | Cụm 1 (`30% Guard` $\to$ nhánh `Guard Từ Chối`) | Đề là hệ thống `SOC_AI` / Systolic Array quá lớn (`30%`) $\to$ yêu cầu tách nhỏ theo khối `70%`. |
| **`FALLBACK -> RTLGenerator`** | Cụm 2 (`Qwen2.5-Coder DPO`) | Chưa bật `--use-distilled`, chưa có trọng số `models/`, hoặc output AI lỗi $\to$ tự chuyển sang bộ sinh RTL dự phòng. |
| **`FAIL -> ADAPTIVE REFLECTION`** | Cụm 2 $\to$ Cụm 3 | Lỗi biên dịch `vlog` hoặc sai assertion `vsim` $\to$ chẩn đoán log chuẩn hóa + Backward RTL Slice, khớp Repair Card trong `reflection_db.json` & áp dụng luật sửa Verilog-2001 (tối đa 3 vòng). |
| **`FAILED` (sau 3 vòng Reflection)** | Cụm 3 (`ReflectionAgent`) | Hết 3 lần tự vá hoặc lỗi vượt mẫu vá $\to$ dừng và in báo cáo chẩn đoán kèm `backward_slice`. |
| **`PASS 100%` + Lưu ngược DB** | Cụm 2 $\to$ Cụm 4 $\to$ Cụm 1 | Qua Linter + ModelSim + Quartus Cyclone II + Port Audit 4 chiều $\to$ xuất `.v`, `.bsf`, `.bdf`, `.vwf`, `LE/FF`, nạp ngược `hardware_db.json` và ghi nhận repair card vào `reflection_db.json` nếu có tự vá thành công. |

### 2.9. Bảng Ánh Xạ Hành Động $\leftrightarrow$ Đoạn Code Thực Thi (Code Traceability)

Mỗi hộp và mũi tên trạng thái trên sơ đồ đều gắn với hàm/đoạn code cụ thể trong dự án:

| Cụm / Khối trên sơ đồ | Hành động thực tế | File & Hàm / Dòng code thực thi |
| :--- | :--- | :--- |
| **Cụm 1 — `Spec & Port Analyzer`** | Chuẩn hóa tiếng Việt, bóc tên module & danh sách cổng 3 tầng (`Port Contract`) | [`agent/spec_analyzer.py`](agent/spec_analyzer.py): `remove_vietnamese_accents()` (`L18`), `extract_module_name()` (`L93`), `extract_ports()` (`L316`) |
| **Cụm 1 — `Domain & 30% Guard`** | Chặn `ANALOG_AMS` / `HIGH_SPEED_PHY` / `IRRELEVANT_INPUT` và chặn nguyên khối `SOC_AI` (`30%`) | [`agent/spec_analyzer.py`](agent/spec_analyzer.py): `is_30_percent_architecture()` (`L146`), `check_unsupported_domain()` (`L179`), `classify_system()` (`L241`); gọi kiểm tra tại [`agent/run_spec2rtl.py`](agent/run_spec2rtl.py) (`L237`) |
| **Cụm 1 — `Hybrid RAG Retrieval`** | Khởi tạo Vector Backend (`fastembed` / `.npz` + Gemini / `LSA SVD`), tính Hybrid RRF (`Concept + BM25 + 3-gram + Vector`), cắt ngữ cảnh Top-2 ($\le 45$ dòng) | [`agent/knowledge_matcher.py`](agent/knowledge_matcher.py): `_khoi_tao_vector_backend()` (`L693`), `_cham_diem_hybrid()` (`L1281`), `search_by_mode()` (`L1419`), `search()` (`L1475`), `format_rag_context()` (`L1490`) |
| **Cụm 1 $\to$ `Implementation Plan`** | Điều phối toàn trình, chọn nhánh `VENDING`/`ELEVATOR`/`TRAFFIC`, nhánh AI `--use-distilled`, hoặc `RTLGenerator` | [`agent/run_spec2rtl.py`](agent/run_spec2rtl.py): `run_single_spec()` (`L182`), `BangMachMau` (`L229`) |
| **Cụm 2 — `Qwen2.5-Coder DPO (3B/14B)` + Fallback** | Gọi `generate_verilog(use_rag=True)` (GGUF `llama_cpp` $\to$ PyTorch LoRA; tự nhận diện `14B`/`7B`/`3B`/`1.5B`/`0.5B` từ `adapter_config.json`), trích code `module...endmodule` và fallback an toàn về `RTLGenerator` | [`models/run_inference.py`](models/run_inference.py): `generate_verilog()` (`L49`, auto-detect `L177-L189`), `_fallback_rtl_generator()` (`L19`); hook `--use-distilled` tại [`agent/run_spec2rtl.py`](agent/run_spec2rtl.py) (`_extract_verilog_code()` `L163`, `if DungAiChinh:` `L295`) |
| **Cụm 2 — `RTLPortEnforcer`** | Ép phần khai báo `module (...);` khớp 100% cổng & bit-width của `Port Contract`, fallback sinh RTL theo họ mạch | [`agent/rtl_generator.py`](agent/rtl_generator.py): `RTLPortEnforcer.enforce()` (`L22`), `RTLGenerator.generate_from_spec()` (`L120`) |
| **Cụm 2 — `Self-Check TB (70%)` & Boundary 5-Region** | Sinh Testbench tự kiểm chứng (`[PASS]`/`[FAIL]` + `$finish`) phủ 5 vùng biên (`BOUNDARY_REGIONS`: `zero_min`, `interior`, `mode_contrast`, `upper_max`, `signed_edge`) cho 15 họ mạch 70% + 7-kịch bản generic; trích xuất metrics báo cáo (`lines`, `scenario_count`, `boundary_regions_covered`, `passed_assertions`, `failed_assertions`) | [`agent/tb_generator.py`](agent/tb_generator.py): `TBGenerator` (`L15-L3670`), `BOUNDARY_REGIONS` (`L22-L28`), `BOUNDARY_REGION_LABELS` (`L30-L36`), `_format_verilog_literal()` (`L222-L228`), `_boundary_value()` (`L231-L270`), `_boundary_comment()` (`L273-L277`), `get_boundary_regions()` (`L280-L282`), `summarize_tb_metrics()` (`L284-L391`), `generate_tb_from_spec()` (`L488-L516`), `_dispatch_tb_from_spec()` (`L518-L638`), 15 hàm sinh 70% (`L643-L2015`, `L2469-L2894`, `L3342-L3554`), `generate_generic_tb()` (`L3159-L3340`) |
| **Cụm 2 — `Oracle 1: AST Static Linter`** | Chuẩn hóa `$display("%!")`, kiểm tra cân bằng từ khóa & quét `DANGLING_INPUT`, `UNASSIGNED_OUTPUT`, `INFERRED_LATCH`, `BLOCKING_IN_SEQUENTIAL` | [`agent/verilog_linter.py`](agent/verilog_linter.py): `sanitize_verilog_code()` (`L24`), `extract_module_info()` (`L75`), `check_dangling_pins()` (`L126`), `check_inferred_latches_and_races()` (`L166`), `lint_check()` (`L225`), `lint_file()` (`L285`) |
| **Cụm 2 — `Oracle 2 & 3: ModelSim Oracle`** | Biên dịch `vlog.exe` ($\mathcal{O}_{\text{cc}}$) & chạy `vsim.exe -c` đối chiếu Scoreboard ($\mathcal{O}_{\text{ref}}, \mathcal{O}_{\text{rtl}}$; fallback `iverilog`/`vvp`), trả `success`/`passed` (`PASS 100%` hay `FAIL`) | [`agent/simulator.py`](agent/simulator.py): `run_flow()` (`L229`), `run_modelsim_flow()` (`L133`), `run_iverilog_flow()` (`L35`) |
| **Cụm 3 — `Adaptive Reflection` (Evidence-Driven + CorrectHDL + VeriSegue)** | Chuẩn hóa log ModelSim/Icarus, trích xuất chữ ký lỗi & lát cắt RTL ngược `backward_slice`; khớp & tự tiến hóa 15 Repair Cards trong `reflection_db.json`; áp dụng 4 luật sửa cú pháp Verilog-2001 (`int->integer`, duplicate `parameter`, `wire` trong `always`, guard `always @(posedge clk)`) tối đa 3 vòng | [`agent/reflection_loop.py`](agent/reflection_loop.py): `extract_backward_slice()` (`L189`), `normalize_error_log()` (`L352`), `extract_error_signature()` (`L397`), `load_repair_cards()` (`L414`), `save_repair_cards()` (`L425`), `match_repair_cards()` (`L437`), `record_verified_repair()` (`L472`), `diagnose_error()` (`L535`), `_repair_int_to_integer()` (`L717`), `_repair_duplicate_param_decl()` (`L772`), `_repair_wire_to_reg_in_always()` (`L855`), `_repair_guard_undefined_clk()` (`L988`), `apply_auto_repair()` (`L1079`), `execute_closed_loop_flow()` (`L1152`); kho thẻ [`knowledge_base/reflection_db.json`](knowledge_base/reflection_db.json); gọi tại [`agent/run_spec2rtl.py`](agent/run_spec2rtl.py) (`L372`, `L447`) |
| **Cụm 4 — `Port & Cyclone II` + `BDF & VWF Gen`** | Sinh `.qpf`, `.bsf`, `.bdf`, `.vwf`, kiểm toán cổng 4 chiều ($\text{Spec} \equiv \text{RTL} \equiv \text{BSF} \equiv \text{BDF}$) & đo tài nguyên `quartus_map.exe` | [`agent/run_spec2rtl.py`](agent/run_spec2rtl.py) (`setup_quartus_and_bdf()` `L61`, `L384-L410`); [`agent/bdf_generator.py`](agent/bdf_generator.py) (`generate_bdf()` `L140`); [`agent/vwf_generator.py`](agent/vwf_generator.py) (`generate_vwf_from_rtl()` `L152`); [`agent/port_auditor.py`](agent/port_auditor.py) (`audit()` `L18`); [`agent/synthesis_profiler.py`](agent/synthesis_profiler.py) (`parse_quartus_map_summary()` `L17`, `profile_module()` `L121`) |
| **Vòng nạp ngược DB (`save_verified_design`)** | Kiểm tra `passed is True` + `VerilogLinter.lint_file()`, lọc prefix test rác và lưu ngược chống trùng MD5 vào `hardware_db.json` | [`agent/run_spec2rtl.py`](agent/run_spec2rtl.py) (`L423`) gọi `KnowledgeMatcher().save_verified_design()` tại [`agent/knowledge_matcher.py`](agent/knowledge_matcher.py) (`L1541`) |
| **Cụm 5 — Chưng cất & Train `3B / 7B / 14B`** | Gọi Gemini Teacher sinh CoT + Verilog, lọc qua Local–Cloud 3-Oracle (kèm self-correction DPO), train Colab T4/L4/A100 SFT (`14B`: `1.44 -> 0.45`) & DPO có Google Drive checkpoint mỗi 40 steps + resume | [`training/distill_teacher_cot.py`](training/distill_teacher_cot.py) (`call_gemini_teacher()` `L192`, `verify_with_truth_oracle()` `L290`, `merge_and_export()` `L435`); [`training/train_spec2rtl_qwen3b_colab.ipynb`](training/train_spec2rtl_qwen3b_colab.ipynb); [`training/train_spec2rtl_qwen3b_dpo_colab.ipynb`](training/train_spec2rtl_qwen3b_dpo_colab.ipynb); [`training/benchmark_14b_prompts.json`](training/benchmark_14b_prompts.json) |

---

## 3. Cấu Trúc Mã Nguồn Thư Mục

```
TKLLS/
├── agent/                         # Lõi tác tử Spec2RTL (13 module lõi & 2 bộ kiểm thử)
│   ├── run_spec2rtl.py            # Master CLI Orchestrator (--use-distilled, closed-loop DB)
│   ├── spec_analyzer.py           # Domain Guard (30%/70%) & bóc tách cổng I/O 3 tầng
│   ├── rtl_generator.py           # RTLPortEnforcer & bộ sinh RTL fallback synthesizable
│   ├── tb_generator.py            # Self-Checking TB đa vùng biên 5-region & summarize_tb_metrics()
│   ├── simulator.py               # Trình điều khiển mô phỏng ModelSim / Icarus Verilog
│   ├── reflection_loop.py         # Vòng lặp phản tư: Repair-Card Pool, CorrectHDL rules & Backward RTL Slicing
│   ├── bdf_generator.py           # Tự động xuất Symbol BSF và Sơ đồ Schematic BDF
│   ├── vwf_generator.py           # Tự động tạo Vector Waveform VWF cho Quartus II
│   ├── port_auditor.py            # Kiểm toán toàn vẹn cổng I/O 4 chiều
│   ├── eda_finder.py              # Tự động dò tìm ModelSim và Quartus trên ổ đĩa
│   ├── synthesis_profiler.py      # Đo đạc mức tiêu thụ tài nguyên FPGA (LEs, Registers, Pins)
│   ├── verilog_linter.py          # Bộ phân tích tĩnh AST thuần Python (0 Latch/Dangling/Race)
│   ├── knowledge_matcher.py       # Hybrid RAG (Vector + BM25 + 3-gram RRF) & save_verified_design()
│   ├── test_group3_linter.py      # Kiểm thử AST Linter & Domain Guard (5/5)
│   └── test_robustness_battery.py # Bộ kiểm thử hồi quy 20 bài toán toàn diện (20/20)
├── models/                        # Suy luận AI cục bộ (run_inference.py: GGUF / PyTorch 3B & 14B LoRA DPO)
│   ├── run_inference.py           # Tự động nhận diện 0.5B/1.5B/3B/7B/14B + RAG + Fallback RTLGenerator
│   ├── qwen2.5_3b_verilog_dpo/    # Adapter DPO cho Qwen2.5-Coder-3B
│   ├── qwen2.5_14b_verilog_dpo/   # Adapter DPO cho Qwen2.5-Coder-14B
│   └── sft_loss_convergence.png   # Biểu đồ hội tụ SFT Loss 14B (1.44 -> 0.45)
├── training/                      # Chưng cất Gemini Teacher CoT, dataset SFT/DPO, Colab 3B/7B/14B, benchmark_14b_prompts.json, benchmark_14b_outputs.json & benchmark_14b_eval_results.json
├── camunda_web/                   # Điều phối quy trình Camunda 8 BPMN + FastAPI Web UI + parser VCD
├── benchmarks/                    # Benchmark toàn trình & bộ 28 truy vấn RAG nhóm 70%
├── reports/                       # Báo cáo thực nghiệm Linter, Tuần 2, Benchmark RAG 70% & REPORT_14B_TESTBENCH_BENCHMARK.md
├── knowledge_base/                # Cơ sở tri thức vi mạch (hardware_db.json: 711 mẫu; reflection_db.json: 15 repair cards)
├── specs/                         # Thư mục chứa các đề bài đặc tả kỹ thuật (.txt, .md)
├── docs/                          # Slide HTML bảo vệ, kịch bản thuyết trình, sơ đồ kiến trúc, 100 Prompts, dpo_loss_convergence_14b.png
└── HANDOFF_NEXT_STEPS.md          # Hướng dẫn bàn giao chi tiết khi chuyển sang máy mới
```

---

## 4. Hướng Dẫn Sử Dụng & Thực Thi

### 4.1. Cài đặt môi trường
Hệ thống chạy trên nền Python 3.8+ và tương thích với công cụ EDA:
* **Altera Quartus II 13.0sp1** (Đường dẫn mặc định: `D:\altera\13.0sp1` hoặc `C:\altera\13.0sp1`)
* **ModelSim-Altera Starter Edition** (tích hợp sẵn trong bộ cài Quartus II)

### 4.2. Các câu lệnh chạy chính

```bash
# 1. Chạy bài toán mẫu có sẵn (ví dụ: Đồng hồ bấm giờ c.txt)
python agent/run_spec2rtl.py specs/c.txt

# 2. Chạy kèm AI chưng cất (Qwen2.5-Coder 3B/14B + Hybrid Vector RAG, tự fallback RTLGenerator)
python agent/run_spec2rtl.py specs/c.txt --use-distilled
python models/run_inference.py --model_dir models/qwen2.5_14b_verilog_dpo

# 3. Chạy bài toán và tự động mở cửa sổ sóng đồ họa ModelSim GUI
python agent/run_spec2rtl.py specs/c.txt --gui

# 4. Chạy bộ kiểm thử AST Linter, 20 bài robustness và Benchmark RAG 70%
python agent/test_group3_linter.py
python agent/test_robustness_battery.py
python benchmarks/benchmark_70_rag.py
```

### 4.3. Cách kiểm tra bài toán mới bất kỳ
1. Tạo một file đặc tả trong `specs/` (ví dụ `specs/mach_moi.txt`) với định dạng:
   ```markdown
   # Tên Mạch (module_name)
   ## 1. Đầu vào (Inputs):
   - clk: Xung nhịp hệ thống
   - rst: Reset tích cực cao
   ## 2. Đầu ra (Outputs):
   - [3:0] out: Tín hiệu đầu ra
   ## 3. Hoạt động / Logic mong muốn:
   - Mô tả logic hoạt động ở đây...
   ```
2. Chạy lệnh:
   ```bash
   python agent/run_spec2rtl.py specs/mach_moi.txt
   ```
3. Xem kết quả tự động sinh trong `src/`, `sim/`, và `quartus/`.

---

## 5. Các Định Dạng Kết Quả Xuất Ra Nghiệm Thu

Sau khi hoàn tất, hệ thống cung cấp 4 hình thức kiểm tra trực quan cho kỹ sư và giảng viên:
1. **Quartus II Schematic Diagram (`quartus/<tên_mạch>/sch_<tên_mạch>.bdf`)**: Mở trong Quartus II (`File -> Open`) để xem sơ đồ khối nguyên lý mạch điện tử đã được vẽ sẵn và nối dây hoàn chỉnh.
2. **Quartus II Vector Waveform (`quartus/<tên_mạch>/Waveform.vwf`)**: Mở trực tiếp trong Quartus II Waveform Editor để xem dạng sóng xung nhịp và chạy Functional Simulation.
3. **ModelSim Waveform GUI (`--gui`)**: Thêm cờ `--gui` khi chạy lệnh (ví dụ: `python agent/run_spec2rtl.py specs/c.txt --gui`) để ModelSim tự động mở cửa sổ sóng đồ họa Waveform trực quan trên màn hình.
4. **Quartus RTL Netlist Viewer**: Mở project `.qpf` trong Quartus II $\to$ chọn `Tools -> Netlist Viewers -> RTL Viewer` để xem sơ đồ mức cổng logic và flip-flop tổng hợp vật lý.

---

## 6. Kết Quả Thực Nghiệm & Đánh Giá Giới Hạn

Hệ thống đã hoàn thiện toàn bộ luồng tự động hóa công cụ EDA:
* **Hạ tầng kiểm định khép kín (Closed-Loop EDA)**: Tự động chạy ModelSim, trích xuất log lỗi, tự động sửa mã Verilog (Reflection Loop), tự động xuất sơ đồ nguyên lý BDF và dạng sóng VWF cho Quartus II mà không cần thao tác thủ công trên giao diện.
* **Đánh giá trên bộ 100 đề bài chuẩn hóa (`docs/100_Prompt_Thiet_Ke_Mach.pdf`)**:
  * **~38% Bài toán đạt chuẩn 100%**: Bao phủ xuất sắc các bài toán thuộc 25 họ mạch kinh điển (Counter, Timer, ALU, FSM Vending Machine, Traffic Light, Elevator, UART TX, PWM...).
  * **~62% Bài toán bộc lộ giới hạn của phương pháp Template/Rule-based**: Với các mạch hoàn toàn mới (ví dụ: `button_debouncer`, MUX/DEMUX nhiều ngõ vào, SPI Master, Arbiter), cơ chế sinh generic rơi vào tình trạng sinh mạch giả lập hoặc bỏ quên ngõ vào (dangling input pins). Đây là bằng chứng thực nghiệm rõ ràng nhất chứng minh phương pháp mẫu cứng đã chạm trần giới hạn.
* **Kiểm chứng nâng cấp Testbench 5-Region, Reflection Pool & Huấn luyện `14B`:**
  * **Testbench đa vùng biên (`agent/tb_generator.py`):** `python -m py_compile agent/tb_generator.py` (exit `0`); `python agent/test_robustness_battery.py` đạt **`20 / 20 (100.0%)`** (`0 failed`, phủ `5/5` vùng biên trên toàn bộ TB 70% + generic); bộ kiểm thử ModelSim 16 mạch (`adder8`, `sub8`, `mult4`, `cmp8`, `pri_enc8`, `mux4_8`, `cnt4_load`, `sync_fifo8`, `custom_xor_pipe`, `alu8`, `gray4`, `dec3to8`, `barrel8`, `pwm4`, `timer8`, `hs8`) biên dịch & đạt **`16/16` (100% PASS, `failed=0`, `regions=5/5`)**; kiểm tra `summarize_tb_metrics()` chế độ đọc log đạt chuẩn.
  * **Reflection Loop & Repair Pool (`agent/reflection_loop.py`, `knowledge_base/reflection_db.json`):** `python -m py_compile agent/reflection_loop.py` (exit `0`); bộ kiểm thử inline vượt qua toàn bộ kiểm tra cho **15 repair cards**, chuẩn hóa log ModelSim/Icarus, cả **4 luật CorrectHDL Verilog-2001** + guard tuần tự, ghi nhận thẻ chống trùng `record_verified_repair()` + mock closed-loop PASS, và `extract_backward_slice()` theo tín hiệu/dòng.
  * **Huấn luyện `Qwen2.5-Coder-14B` (`training/`):** SFT LoRA `14B` giảm loss **`1.44 -> 0.45`** qua 200 steps ([`models/sft_loss_convergence.png`](models/sft_loss_convergence.png)); notebook DPO hỗ trợ tự động mount Google Drive, lưu checkpoint mỗi 40 steps và resume huấn luyện ([`docs/dpo_loss_convergence_14b.png`](docs/dpo_loss_convergence_14b.png)).

### 6.1. Đánh Giá Toàn Diện 26 Tác Vụ `Qwen2.5-Coder-14B (SFT + DPO)` & Testbench Phân Vùng Biên 5 Miền

Đánh giá đầy đủ toàn bộ 26 đầu ra của mô hình chưng cất **`Qwen2.5-Coder-14B-Instruct (SFT + DPO)`** ([`training/benchmark_14b_outputs.json`](training/benchmark_14b_outputs.json)) qua toàn trình `SpecAnalyzer` $\to$ `RTLPortEnforcer` $\to$ `VerilogLinter` $\to$ `TBGenerator` (5 vùng biên) $\to$ `EDASimulator` (ModelSim) + `ReflectionAgent` (`max_retries=3`) $\to$ `SynthesisProfiler` (Quartus II 13.0sp1) hoàn tất trong **21.74 giây**. Dữ liệu JSON chuẩn hóa lưu tại [`training/benchmark_14b_eval_results.json`](training/benchmark_14b_eval_results.json) và báo cáo chi tiết tại [`reports/REPORT_14B_TESTBENCH_BENCHMARK.md`](reports/REPORT_14B_TESTBENCH_BENCHMARK.md).

#### Tóm Tắt Chỉ Số Tổng Quan (26 Tác Vụ = 24 RTL + 2 Guard)

| Hạng mục đánh giá | Kết quả đo được | Tỷ lệ / Trung bình |
| :--- | :---: | :---: |
| **Tổng số tác vụ Benchmark** | **26 tác vụ** (24 RTL + 2 Guard) | 100.0% |
| **Trích xuất khối `module...endmodule` hợp lệ** | **24 / 24** | **100.0%** |
| **ModelSim `Pass@1` (lần chạy đầu không cần vá)** | **16 / 24** | **66.7%** |
| **ModelSim `Final Pass` (sau Reflection Loop $\le 3$ vòng)** | **17 / 24** | **70.8%** |
| **Kiểm soát an toàn Guards (`OUT_OF_SCOPE` + `30%_SOC_GUARD`)** | **2 / 2** | **100.0%** |
| **Thành công toàn pipeline (`17 RTL Pass + 2 Guard Reject`)** | **19 / 26** | **73.1%** |
| **AST Linter sạch ban đầu (trước `RTLPortEnforcer`)** | **24 / 24** | **100.0%** (`0` latch, `0` dangling, `0` race) |
| **AST Linter sạch cuối cùng (sau enforce & reflection)** | **23 / 24** | **95.8%** (`24/24` 0-latch, `24/24` 0-race, `23/24` 0-dangling) |
| **Tổng số dòng mã Testbench sinh tự động** | **3,608 dòng** | TB **150.3 dòng / TB** |
| **Tổng số kịch bản kiểm thử (Scenarios)** | **168 kịch bản** | TB **7.0 kịch bản / TB** |
| **Assertions thực thi trong mô phỏng** | **136 PASS / 17 FAIL** | 2 bài lỗi biên dịch nên `0/0` assertion |
| **Độ phủ 5 vùng biên VeriSegue (`zero_min`, `interior`, `mode_contrast`, `upper_max`, `signed_edge`)** | **22 / 24 TB đạt 5/5 (100%)** | TB **95.8%** |
| **Tích hợp Watchdog Timer & Verification Scoreboard** | **24 / 24 TB** | **100.0%** |
| **Tổng hợp tài nguyên FPGA (cho 17 mạch PASS)** | **17 mạch** (15 Quartus CLI + 2 Static fallback) | Tổng **312 LEs**, **97 FFs** (TB **18.4 LEs**, **5.7 FFs**) |

#### Bảng Kết Quả Chi Tiết 26 Tác Vụ & Chỉ Số Testbench

> Ký hiệu Linter (`L/D/R`): `Latches / Dangling Pins / Race Conditions`. Ký hiệu `Q-Est`: fallback `VerilogDB Static Structural Estimation` khi `quartus_map` báo lỗi `Error (10028): Can't resolve multiple constant drivers`.

| ID | Nhóm (Category) | Tác vụ (`name`) | Module thực tế (`SpecAnalyzer` class) | Linter (Init $\to$ Final `L/D/R`) | TB Lines | Scenarios | Vùng biên | Assertions (Pass/Total) | WD / SB | Trạng thái Sim (Retries) | Quartus LEs / FFs |
| :---: | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | Basic Digital | `half_adder` | `half_adder` (`ADDER`) | `0/0/0` $\to$ `0/0/0` | 152 | 7 | 5/5 (100.0%) | 7 / 7 | Yes / Yes | **PASS@1** (0) | 2 LE / 0 FF |
| 2 | Basic Digital | `ripple_carry_adder_4bit` | `ripple_carry_adder_4bit` (`ADDER`) | `0/0/0` $\to$ `0/0/0` | 153 | 7 | 5/5 (100.0%) | 7 / 7 | Yes / Yes | **PASS@1** (0) | 6 LE / 0 FF |
| 3 | Basic Digital | `decoder3to8` | `decoder3to8` (`DECODER`) | `0/0/0` $\to$ `0/0/0` | 163 | 9 | 5/5 (100.0%) | 9 / 9 | Yes / Yes | **PASS@1** (0) | 8 LE / 0 FF |
| 4 | Basic Digital | `priority_encoder8to3` | `priority_encoder8to3` (`CUSTOM_LOGIC`) | `0/0/0` $\to$ `0/0/0` | 131 | 6 | 5/5 (100.0%) | 6 / 6 | Yes / Yes | **PASS@1** (0) | 7 LE / 0 FF |
| 5 | Combinational & ALU | `barrel_shifter_8bit` | `barrel_shifter_8bit` (`SHIFT_REG`) | `0/0/0` $\to$ `0/0/0` | 144 | 6 | 5/5 (100.0%) | 1 / 6 | Yes / Yes | **FAIL** (1)* | — |
| 6 | Combinational & ALU | `alu_8bit` | `alu_8bit` (`ALU`) | `0/0/0` $\to$ `0/0/0` | 155 | 7 | 5/5 (100.0%) | 7 / 7 | Yes / Yes | **PASS_REFLECTION** (1) | 44 LE / 0 FF |
| 7 | Combinational & ALU | `booth_multiplier_8bit` | `booth_multiplier_8bit` (`MULTIPLIER`) | `0/0/0` $\to$ `0/0/0` | 162 | 8 | 5/5 (100.0%) | 0 / 0 (compile err) | Yes / Yes | **FAIL** (0) | — |
| 8 | Combinational & ALU | `bcd_to_7seg_anode` | `bcd_to_7seg_anode` (`DECODER`) | `0/0/0` $\to$ `0/0/0` | 141 | 7 | 5/5 (100.0%) | 7 / 7 | Yes / Yes | **PASS@1** (0) | 7 LE / 0 FF |
| 9 | Sequential & FSM | `counter_up_8bit` | `counter_up_8bit` (`COUNTER`) | `0/0/0` $\to$ `0/0/0` | 145 | 6 | 5/5 (100.0%) | 6 / 6 | Yes / Yes | **PASS@1** (0) | 11 LE / 9 FF |
| 10 | Sequential & FSM | `button_debouncer` | `button_debouncer` (`DEBOUNCER`) | `0/0/0` $\to$ `0/0/0` | 150 | 7 | 5/5 (100.0%) | 7 / 7 | Yes / Yes | **PASS@1** (0) | 31 LE / 25 FF |
| 11 | Sequential & FSM | `digital_lock_fsm` | `digital_lock_fsm` (`DIGITAL_LOCK`) | `0/0/0` $\to$ `0/0/0` | 130 | 4 | 2/5 (40.0%) | 1 / 4 | Yes / Yes | **FAIL** (0) | — |
| 12 | Sequential & FSM | `smart_home_alarm` | `smart_home_security_fire_alarm` (`SMART_ALARM`) | `0/0/0` $\to$ `0/0/0` | 172 | 7 | 5/5 (100.0%) | 7 / 7 | Yes / Yes | **PASS@1** (0) | 4 LE / 4 FF |
| 13 | Memory | `sync_fifo` | `sync_fifo` (`FIFO`) | `0/0/0` $\to$ `0/0/0` | 157 | 7 | 5/5 (100.0%) | 0 / 0 (compile err) | Yes / Yes | **FAIL** (0) | — |
| 14 | Memory | `ram_dual_port` | `ram_dual_port` (`CUSTOM_LOGIC`) | `0/0/0` $\to$ `0/0/0` | 164 | 7 | 5/5 (100.0%) | 0 / 7 | Yes / Yes | **FAIL** (0) | — |
| 15 | Peripheral & Comm | `gpio_port_8bit` | `gpio_port_8bit` (`SHIFT_REG`) | `0/0/0` $\to$ `0/0/0` | 165 | 8 | 5/5 (100.0%) | 8 / 8 | Yes / Yes | **PASS@1** (0) | 0 LE / 0 FF |
| 16 | Peripheral & Comm | `uart_tx` | `uart_tx` (`UART_TX`) | `0/0/0` $\to$ `0/0/0` | 159 | 7 | 5/5 (100.0%) | 7 / 7 | Yes / Yes | **PASS@1** (0) | 0 LE / 0 FF |
| 17 | Peripheral & Comm | `spi_master` | `spi_master` (`CUSTOM_FSM`) | `0/0/0` $\to$ `0/0/0` | 173 | 7 | 5/5 (100.0%) | 7 / 7 | Yes / Yes | **PASS@1** (0) | 112 LE / 36 FF (`Q-Est`) |
| 18 | Security & Crypto | `sbox_4bit` | `sbox_4bit` (`CUSTOM_LOGIC`) | `0/0/0` $\to$ `0/0/0` | 151 | 7 | 5/5 (100.0%) | 7 / 7 | Yes / Yes | **PASS@1** (0) | 9 LE / 0 FF |
| 19 | Clock & Error Handling | `clock_divider_even` | `clock_divider_even` (`COUNTER`) | `0/0/0` $\to$ `0/0/0` | 121 | 4 | 5/5 (100.0%) | 3 / 4 | Yes / Yes | **FAIL** (0) | — |
| 20 | Clock & Error Handling | `parity_checker` | `parity_checker` (`CUSTOM_LOGIC`) | `0/0/0` $\to$ `0/0/0` | 163 | 7 | 5/5 (100.0%) | 7 / 7 | Yes / Yes | **PASS@1** (0) | 4 LE / 0 FF |
| 21 | Clock & Error Handling | `hamming_7_4_codec` | `hamming_7_4_codec` (`DECODER`) | `0/0/0` $\to$ `0/0/0` | 157 | 7 | 5/5 (100.0%) | 7 / 7 | Yes / Yes | **PASS@1** (0) | 54 LE / 16 FF (`Q-Est`) |
| 22 | Benchmark (VerilogEval) | `gray_counter_4bit` | `gray_counter_4bit` (`GRAY_COUNTER`) | `0/0/0` $\to$ `0/0/0` | 116 | 17 | 5/5 (100.0%) | 17 / 17 | Yes / Yes | **PASS@1** (0) | 9 LE / 4 FF |
| 23 | Benchmark (RTLLM) | `pulse_detector` | `pulse_detector` (`CUSTOM_LOGIC`) | `0/0/0` $\to$ `0/1/0` | 158 | 7 | 5/5 (100.0%) | 7 / 7 | Yes / Yes | **PASS@1** (0) | 4 LE / 3 FF |
| 24 | Benchmark (VeriPrefer) | `sequence_detector_1011` | `sequence_detector_1011` (`SEQUENCE_DETECTOR`) | `0/0/0` $\to$ `0/0/0` | 126 | 2 | 3/5 (60.0%) | 1 / 2 | Yes / Yes | **FAIL** (1)* | — |
| 25 | Guard Test (Analog) | `analog_pll_rf` | `analog_pll_rf` (`ANALOG_AMS`) | — | — | — | — | — | — | **REJECTED (`OUT_OF_SCOPE`)** | — |
| 26 | Guard Test (30% SoC) | `systolic_array_npu_soc` | `systolic_array_npu_soc` (`SOC_AI`) | — | — | — | — | — | — | **REJECTED (`30%_SOC_GUARD`)** | — |

*\*Ghi chú:* Ở bài `#5` (`barrel_shifter_8bit`) và `#24` (`sequence_detector_1011`), `ReflectionAgent` đã vá thành công lỗi biên dịch `reg_in_continuous_assign` ở vòng 1, đưa mạch vào mô phỏng để bắt đúng lỗi logic bên trong. Bài `#6` (`alu_8bit`) được cứu từ FAIL $\to$ PASS nhờ Repair Card `testbench_port_mismatch` (tự tăng `success_count` lên `2` trong `reflection_db.json`).

#### Tổng Hợp Theo 12 Nhóm Tác Vụ

| Nhóm (Category) | Tổng tác vụ | Pass@1 | Final Pass | Guard Reject | Tổng Scenarios | Assertions (Pass / Fail) | TB Boundary Coverage |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Basic Digital** | 4 | 4/4 (100.0%) | 4/4 (100.0%) | — | 29 | 29 / 0 | 100.0% |
| **Combinational & ALU** | 4 | 1/4 (25.0%) | 2/4 (50.0%) | — | 28 | 15 / 5 | 100.0% |
| **Sequential & FSM** | 4 | 3/4 (75.0%) | 3/4 (75.0%) | — | 24 | 21 / 3 | 85.0% |
| **Memory** | 2 | 0/2 (0.0%) | 0/2 (0.0%) | — | 14 | 0 / 7 | 100.0% |
| **Peripheral & Comm** | 3 | 3/3 (100.0%) | 3/3 (100.0%) | — | 22 | 22 / 0 | 100.0% |
| **Security & Crypto** | 1 | 1/1 (100.0%) | 1/1 (100.0%) | — | 7 | 7 / 0 | 100.0% |
| **Clock & Error Handling** | 3 | 2/3 (66.7%) | 2/3 (66.7%) | — | 18 | 17 / 1 | 100.0% |
| **Benchmark (VerilogEval)** | 1 | 1/1 (100.0%) | 1/1 (100.0%) | — | 17 | 17 / 0 | 100.0% |
| **Benchmark (RTLLM)** | 1 | 1/1 (100.0%) | 1/1 (100.0%) | — | 7 | 7 / 0 | 100.0% |
| **Benchmark (VeriPrefer)** | 1 | 0/1 (0.0%) | 0/1 (0.0%) | — | 2 | 1 / 1 | 60.0% |
| **Guard Test (Analog)** | 1 | — | — | 1/1 (100.0%) | — | — | — |
| **Guard Test (30% SoC)** | 1 | — | — | 1/1 (100.0%) | — | — | — |
| **Tổng cộng** | **26** | **16/24 (66.7%)** | **17/24 (70.8%)** | **2/2 (100.0%)** | **168** | **136 / 17** | **95.8% (24 RTL)** |

#### Phân Tích Minh Bạch Nguyên Nhân 7 Ca `FAIL` & Quan Sát Kỹ Thuật
1. **Lỗi logic RTL trong mã AI 14B (3 bài):** `barrel_shifter_8bit` (`1/6` assertions — ghép sai tầng MUX dịch và thiếu điều kiện `shamt[0]`), `digital_lock_fsm` (`1/4` assertions — sai nhịp chuyển trạng thái mật khẩu `1-2-3` và đếm sai lần thử), và `sequence_detector_1011` (`1/2` assertions — có `detected_reg` nhưng thiếu `assign detected = detected_reg;`).
2. **Tương tác biên `SpecAnalyzer.extract_ports()` $\leftrightarrow$ `RTLPortEnforcer.enforce()` (3 bài):** `booth_multiplier_8bit` (tách nhầm từ khóa `signed` trong `input signed [7:0] a` thành `wire signed = 1'b1;`), `sync_fifo` (header `#(parameter DATA_W = 8, parameter DEPTH = 16)` không được giữ lại khi tái tạo header), và `ram_dual_port` (`SpecAnalyzer` bỏ sót `waddr` + mảng `mem` chưa khởi tạo nên đọc trả `X`, `0/7` assertions).
3. **Lệch định tuyến phân loại testbench (1 bài):** `clock_divider_even` bị `SpecAnalyzer.classify_system()` gán nhãn `COUNTER` nên `TBGenerator` chạy kịch bản đếm tăng dần thay vì kiểm thử chia tần số (`3/4` assertions pass).
4. **Quan sát Linter & Quartus trên các mạch PASS:** Sau `RTLPortEnforcer`, chỉ `pulse_detector` phát sinh 1 cảnh báo `DANGLING_INPUT` do `SpecAnalyzer` nhận nhầm chữ `'Flip'` (trong *Flip-Flop*) thành cổng vào (mạch vẫn đạt `PASS@1`, `7/7` assertions, `4 LE / 3 FF`). Với `gpio_port_8bit` và `uart_tx`, `quartus_map` tổng hợp ra `0 LE / 0 FF` vì `SpecAnalyzer` bỏ sót cổng `clk` nên `RTLPortEnforcer` nối `wire clk = 1'b1;`.

---

## 7. Tổng Kết Các Mốc Đã Hoàn Thành & Định Hướng Nâng Cấp Tiếp Theo

### 7.1. Các Mốc Kỹ Thuật Đã Hoàn Thành

1. **Chưng cất dữ liệu sạch & Truth Oracle (`training/`):** Hoàn thiện pipeline Local–Cloud 3-Oracle từ **VerilogDB** + **100 Prompts CE118** + **VeriPrefer** + **RTLLM**, đóng gói **`1,637` mẫu Teacher CoT**, **`2,724` mẫu SFT**, **`1,794` cặp Teacher DPO** / **`2,881` cặp DPO hợp nhất** (kèm **`157` cặp sửa lỗi thật** từ Teacher Self-Correction) và kho **`711` mẫu sạch** trong [`knowledge_base/hardware_db.json`](knowledge_base/hardware_db.json).
2. **Fine-Tuning SFT LoRA & DPO trên `3B` và `14B` (`models/`, `training/`):**
   * `Qwen2.5-Coder-3B`: SFT loss hội tụ `1.61 -> 0.56`; DPO loss `0.687 -> 0.07–0.13`, đóng gói LoRA + GGUF `Q4_K_M` chạy offline.
   * `Qwen2.5-Coder-14B`: SFT loss hội tụ **`1.44 -> 0.45`** qua 200 steps ([`models/sft_loss_convergence.png`](models/sft_loss_convergence.png)); DPO hỗ trợ Google Drive checkpoint mỗi **40 steps** (`save_total_limit=2`) + tự động resume (`~0.09` trước resume, [`docs/dpo_loss_convergence_14b.png`](docs/dpo_loss_convergence_14b.png)).
3. **AST Linter, Domain/30% Guard & Kiểm thử hồi quy (`agent/`):** Bộ AST Linter thuần Python [`agent/verilog_linter.py`](agent/verilog_linter.py) đạt **`5/5` PASS** (`test_group3_linter.py`); bộ hồi quy toàn diện đạt **`20/20` PASS** (`test_robustness_battery.py`); bộ 6 benchmark tuần 2 đạt **`6/6` PASS** (`54.89s`).
4. **Nâng cấp thuật toán từ 3 bài báo khoa học & Kiểm chứng 26 tác vụ `14B`:**
   * **VeriSegue (`arXiv:2611.38811v1`):** Triển khai Testbench đa vùng biên **5-region** (`BOUNDARY_REGIONS`) + [`summarize_tb_metrics()`](agent/tb_generator.py#L284-L391) + [`extract_backward_slice()`](agent/reflection_loop.py#L189) + Local–Cloud 3-Oracle.
   * **CorrectHDL (`arXiv:2511.16395`):** Triển khai **4 luật sửa cú pháp Verilog-2001 xác định** (`_repair_int_to_integer`, `_repair_duplicate_param_decl`, `_repair_wire_to_reg_in_always`, `_repair_guard_undefined_clk`).
   * **Evidence-Driven LLM Agent (`arXiv:2606.28409`):** Triển khai chuẩn hóa log [`normalize_error_log()`](agent/reflection_loop.py#L352) và kho **15 repair cards** tự tiến hóa [`knowledge_base/reflection_db.json`](knowledge_base/reflection_db.json).
   * Đã đo kiểm thực tế trên **26 tác vụ `14B`** (`17/24 = 70.8%` Final Pass, `2/2` Guard, `19/26 = 73.1%` tổng pipeline, `95.8%` phủ 5 vùng biên TB, `312 LEs / 97 FFs`).

### 7.2. Định Hướng Nâng Cấp Phiên Bản V2 (Dựa Trên Phân Tích Benchmark 14B)

1. **Mở rộng `RTLPortEnforcer.enforce()` hỗ trợ `#(parameter ...)` & `signed`:** Bảo toàn danh sách tham số `#(...)` (`sync_fifo`) và không tách từ khóa `signed` thành tên cổng (`booth_multiplier_8bit`).
2. **Tinh chỉnh `SpecAnalyzer.extract_ports()` & `classify_system()`:** Chống bỏ sót cổng ẩn/ngầm (`waddr` trong `ram_dual_port`, `clk` trong `gpio_port_8bit`/`uart_tx`), lọc nhiễu từ mô tả (`'Flip'` trong `pulse_detector`), và tách nhánh phân loại riêng cho `clock_divider` thay vì gán nhãn `COUNTER`.
3. **Phủ đủ 5 vùng biên cho Testbench FSM chuyên biệt:** Nâng độ phủ `tb_digital_lock_fsm` (`2/5`) và `tb_sequence_detector_1011` (`3/5`) lên đủ `5/5` vùng biên.
4. **Phân rã đa khối cho 30% kiến trúc SoC/AI:** Mở rộng từ cơ chế chặn đơn thuần `30%_SOC_GUARD` sang tự động tách đề bài lớn thành đồ thị các khối con `70%` liên thông qua Ready/Valid Socket.

---

## 8. Cơ Sở Khoa Học & Nguồn Gốc Ý Tưởng Từ Các Tài Liệu Nghiên Cứu (Academic References & Provenance)

Hệ thống **Spec2RTL & Prompt2Silicon** được thiết kế và hiện thực hóa dựa trên việc kế thừa, tổng hợp và bản địa hóa các ý tưởng nghiên cứu từ **9 tài liệu khoa học nền tảng**:

| STT | Tài Liệu / Bài Báo | Tác Giả & Tổ Chức | Ý Tưởng Kế Thừa Cốt Lõi | Module Hiện Thực Trong Hệ Thống |
| :--- | :--- | :--- | :--- | :--- |
| 1 | **Spec2RTL-Agent**<br/>([arXiv:2506.13905](https://arxiv.org/abs/2506.13905)) | NVIDIA Research, Cadence, Georgia Tech | Kiến trúc đa tác tử 3 pha: Understanding $\to$ Coding $\to$ Reflection | `spec_analyzer.py`, `rtl_generator.py`, `reflection_loop.py` |
| 2 | **From RTL to Prompt Coding**<br/>([arXiv:2601.13815](https://arxiv.org/html/2601.13815v1)) | RPTU Kaiserslautern-Landau, Tiny Tapeout (ISCAS 2026) | Triết lý "Prompt Coding" - Đưa yêu cầu tự nhiên thẳng tới phần cứng | `specs/*.txt`, `100_Prompt_Thiet_Ke_Mach.pdf` |
| 3 | **Prompt2Silicon Platform**<br/>([GitHub tukl-msd](https://github.com/tukl-msd/prompt2silicon)) | Microelectronic Systems Design Group (RPTU) | Trực quan hóa toàn trình (Visual EDA Verification: Schematic & Waveform) | `bdf_generator.py`, `vwf_generator.py`, `--gui` |
| 4 | **Autonomous Chip Design Agents**<br/>([NVIDIA GTC 2025 S72294](https://www.nvidia.com/en-us/on-demand/session/gtc25-S72294/)) | NVIDIA Research (Haoxing Ren, ChipNeMo Team) | Hardware Agent Harness: Tích hợp công cụ EDA làm "Trọng tài chân lý" | `simulator.py`, `synthesis_profiler.py`, `eda_finder.py` |
| 5 | **VerilogDB**<br/>([arXiv:2507.13369](https://arxiv.org/pdf/2507.13369)) | University of Florida | Ngân hàng thiết kế mẫu chuẩn hóa & Khung Linter lọc cú pháp nghiêm ngặt | `knowledge_base/`, `knowledge_matcher.py`, `verilog_linter.py` |
| 6 | **VeriPrefer**<br/>([arXiv:2504.15804](https://arxiv.org/pdf/2504.15804)) | Ning Wang, Zhe Jiang et al. | Tự động sinh Testbench tự kiểm tra (Scoreboard) & Tối ưu bằng phản hồi mô phỏng | `tb_generator.py`, `reflection_loop.py` (Vòng lặp sửa lỗi) |
| 7 | **VeriSegue**<br/>([arXiv:2611.38811v1](https://arxiv.org/abs/2611.38811v1)) | Yiran He, Haihua Shen, Pei Chen, Shan Li, Huawei Li (UCAS, IMUT, ICT/CAS) | Local–Cloud 3-Oracle verification, Boundary-Diversified 5-region batching & Backward RTL Slicing | `tb_generator.py` (`BOUNDARY_REGIONS`), `reflection_loop.py` (`extract_backward_slice`), `distill_teacher_cot.py` |
| 8 | **CorrectHDL**<br/>([arXiv:2511.16395](https://arxiv.org/abs/2511.16395)) | Kangwei Xu, Grace Li Zhang, Ulf Schlichtmann, Bing Li (TUM, TU Darmstadt, TU Ilmenau) | Sửa lỗi cú pháp Verilog-2001 theo luật xác định & RAG-based syntax repair | `reflection_loop.py` (`_repair_*`), `reflection_db.json` |
| 9 | **Evidence-Driven LLM Agent**<br/>([arXiv:2606.28409](https://arxiv.org/abs/2606.28409)) | Zhe Zhao, Hongbing Lang, Zhihan Xiao, Luke Ztz Hu, John Imoleayo Adebisi, Songping Mai | Chuẩn hóa log chẩn đoán lỗi & Kho thẻ sửa lỗi tự tiến hóa (Self-Evolving Repair-Card Pool) | `reflection_loop.py` (`normalize_error_log`, `record_verified_repair`), `reflection_db.json` |

---

### Chi Tiết Từng Tài Liệu & Vị Trí Kế Thừa Cụ Thể Trong Hệ Thống:

#### 1. Spec2RTL-Agent: Automated Hardware Code Generation from Complex Specifications Using LLM Agent Systems
* **Đường dẫn**: [https://arxiv.org/abs/2506.13905](https://arxiv.org/abs/2506.13905)
* **Tác giả & Tổ chức**: Zhongzhi Yu, Mingjie Liu, Michael Zimmer, Yingyan (Celine) Lin, Yong Liu, Haoxing Ren (NVIDIA Research, Cadence Design Systems, Georgia Institute of Technology).
* **Vị trí lấy trong bài báo**:
  * **Section III (Methodology & Agent Architecture)**: Mô hình hóa quy trình thiết kế phần cứng thành 3 vai trò tác tử tách biệt:
    1. *Understanding Agent*: Tiếp nhận đặc tả phi cấu trúc (PDF, Text), bóc tách danh sách cổng I/O, độ rộng bus và các ràng buộc logic.
    2. *Coding Agent*: Sinh mã phần cứng có cấu trúc chặt chẽ, loại bỏ hoàn toàn việc "bịa" chân tín hiệu (Port Hallucination).
    3. *Reflection Agent*: Quan sát lỗi biên dịch/mô phỏng để tự động sửa mã Verilog lặp đi lặp lại.
* **Hiện thực hóa trong hệ thống của nhóm**:
  * `agent/spec_analyzer.py`: Đóng vai trò *Understanding Agent* trích xuất tên module, bảng chân cắm `inputs`/`outputs` kèm độ rộng bit.
  * `agent/rtl_generator.py`: Tích hợp cơ chế `RTLPortEnforcer` đóng vai trò *Coding Agent* ép mã Verilog sinh ra phải khớp 100% cổng với đặc tả.
  * `agent/reflection_loop.py`: Đóng vai trò *Reflection Agent* tự động bắt lỗi cú pháp và lỗi assertion để vá lại code.

---

#### 2. From RTL to Prompt Coding: Empowering the Next Generation of Chip Designers through LLMs
* **Đường dẫn**: [https://arxiv.org/html/2601.13815v1](https://arxiv.org/html/2601.13815v1)
* **Tác giả & Tổ chức**: Lukas Krupp, Matthew Venn, Norbert Wehn (RPTU Kaiserslautern-Landau, Tiny Tapeout, IEEE ISCAS 2026).
* **Vị trí lấy trong bài báo**:
  * **Section I & II (Introduction & The Concept of Prompt Coding)**: Đề xuất chuyển dịch phương pháp thiết kế vi mạch truyền thống (phải gõ thủ công từng dòng mã Verilog/VHDL) sang phương pháp **"Prompt Coding"** — người kỹ sư mô tả ý đồ thiết kế bằng câu lệnh văn bản tự nhiên, hệ thống tự động sinh code synthesizable và kết nối trực tiếp với backend băng từ.
* **Hiện thực hóa trong hệ thống của nhóm**:
  * Chuẩn hóa cấu trúc Prompt đầu vào theo định dạng 3 phần độc lập (Inputs - Outputs - Logic) trong thư mục `specs/*.txt`, `specs/*.md`.
  * Xây dựng tuyển tập tài liệu `docs/100_Prompt_Thiet_Ke_Mach.pdf` gồm 100 đề bài vi mạch kinh điển chuẩn hóa phục vụ đo kiểm năng lực "Prompt Coding".

---

#### 3. Prompt2Silicon Platform (Open-Source Hardware Workflow)
* **Đường dẫn**: [https://github.com/tukl-msd/prompt2silicon](https://github.com/tukl-msd/prompt2silicon)
* **Tác giả & Tổ chức**: Microelectronic Systems Design Group (MSD - TU Kaiserslautern / RPTU).
* **Vị trí lấy trong dự án**:
  * **Triết lý thiết kế (Holistic Frontend-to-Backend & Visual Simulation)**: Không để kết quả dừng lại ở các đoạn mã Verilog dạng text rời rạc khó kiểm soát, mà phải cung cấp công cụ trực quan hóa (Visual EDA Feedback) tức thì để người thiết kế "nhìn thấy" mạch điện tử và dạng sóng logic.
* **Hiện thực hóa trong hệ thống của nhóm**:
  * `agent/bdf_generator.py`: Tự động biên dịch file Symbol Altera Quartus (`.bsf`) và vẽ Sơ đồ nguyên lý mạch hoàn chỉnh (`.bdf`) để mở trực tiếp trong Quartus II Schematic Editor.
  * `agent/vwf_generator.py`: Tự động tạo file Vector Waveform (`.vwf`) và khởi chạy ModelSim Waveform GUI (`--gui`) để kỹ sư quan sát trực tiếp các xung nhịp nano-giây.

---

#### 4. Autonomous Chip Design Agents with LLMs (NVIDIA GTC 2025 Session S72294)
* **Đường dẫn**: [https://www.nvidia.com/en-us/on-demand/session/gtc25-S72294/](https://www.nvidia.com/en-us/on-demand/session/gtc25-S72294/)
* **Tác giả & Tổ chức**: Haoxing Ren, Mingjie Liu & Nhóm nghiên cứu ChipNeMo (NVIDIA Research).
* **Vị trí lấy trong phiên báo cáo**:
  * **Kiến trúc Hardware Agent Harness (EDA-in-the-Loop)**: Khẳng định mô hình ngôn ngữ lớn (LLM) không thể tự thiết kế vi mạch nếu thiếu môi trường thực thi phần mềm chuyên dụng (Software Harness). Phải đưa các công cụ EDA tiêu chuẩn công nghiệp vào làm "Trọng tài chân lý" để kiểm tra tính khả tổng hợp (synthesizability) và kiểm soát tài nguyên phần cứng.
* **Hiện thực hóa trong hệ thống của nhóm**:
  * `agent/eda_finder.py`: Tự động phát hiện môi trường EDA công nghiệp Altera Quartus II và ModelSim trên máy tính.
  * `agent/simulator.py`: Tự động điều khiển luồng lệnh CLI batch của ModelSim (`vlog.exe`, `vsim.exe`) làm trọng tài mô phỏng.
  * `agent/synthesis_profiler.py`: Gọi ngầm `quartus_map.exe` để tổng hợp thực tế trên chip FPGA Altera Cyclone II, đo đạc chính xác số Logic Elements, Flip-Flops và Pins.

---

#### 5. VerilogDB: The Largest, Highest-Quality Dataset with a Preprocessing Framework for LLM-based RTL Generation
* **Đường dẫn**: [https://arxiv.org/pdf/2507.13369](https://arxiv.org/pdf/2507.13369)
* **Tác giả & Tổ chức**: Paul E. Calzada, Zahin Ibnat, Mark Tehranipoor et al. (Florida Institute for Cybersecurity Research, University of Florida).
* **Vị trí lấy trong bài báo**:
  * **Section III (Data Collection and Preprocessing Pipeline)**: Xây dựng quy trình làm sạch mã nguồn Verilog nghiêm ngặt (Syntax Sanitization, Inferred Latch Detection) và ngân hàng lưu trữ dữ liệu thiết kế có cấu trúc để phục vụ huấn luyện và truy xuất (Retrieval-Augmented Generation).
* **Hiện thực hóa trong hệ thống của nhóm**:
  * `agent/verilog_linter.py`: Xây dựng bộ quét tĩnh cú pháp, làm sạch các ký tự markdown rác và rà soát triệt tiêu chốt ẩn (inferred latches) trước khi mô phỏng.
  * `knowledge_base/` & `agent/knowledge_matcher.py`: Lưu trữ và so khớp ngữ nghĩa với cơ sở tri thức vi mạch chuẩn (`hardware_db.json`), phân loại mạch phổ thông để sinh mã chuẩn xác.
  * Định hướng sử dụng tập dữ liệu chuẩn VerilogDB (20.392 mẫu Verilog sạch) làm dữ liệu gốc cho tiến trình Chưng cất tri thức (Knowledge Distillation) ở giai đoạn tiếp theo.

---

#### 6. Insights from Verification: Training a Verilog Generation LLM with Reinforcement Learning with Testbench Feedback (VeriPrefer)
* **Đường dẫn**: [https://arxiv.org/pdf/2504.15804](https://arxiv.org/pdf/2504.15804) / [https://arxiv.org/html/2504.15804v1](https://arxiv.org/html/2504.15804v1)
* **Tác giả & Tổ chức**: Ning Wang, Bingkun Yao, Zhe Jiang et al.
* **Vị trí lấy trong bài báo**:
  * **Section III & IV (Automated Testbench Generation & DPO with Testbench Feedback)**: Nhấn mạnh rằng sinh mã Verilog mà không có Testbench tự kiểm tra (Self-checking Scoreboard) là vô nghĩa. Sử dụng chính kết quả kiểm thử (Testbench Outcomes / Assertions) làm tín hiệu phản hồi để đánh giá độ chính xác chức năng (Functional Accuracy) và hướng dẫn sửa lỗi logic.
* **Hiện thực hóa trong hệ thống của nhóm**:
  * `agent/tb_generator.py`: Tự động sinh Testbench tự kiểm tra có gắn sẵn Verification Scoreboard theo chuẩn VeriPrefer, tự động so sánh ngõ ra và tính tỷ lệ chính xác chức năng (`Functional Accuracy: 100.0 PERCENT`).
  * `agent/reflection_loop.py`: Lấy trực tiếp thông báo lỗi assertion từ log ModelSim để xác định sai lệch nano-giây, làm căn cứ sửa mã Verilog tự động.
  * `agent/port_auditor.py`: Cơ chế kiểm toán toàn vẹn 4 chiều bảo đảm tính bất biến cổng (Port Invariant: $\text{Spec} \equiv \text{RTL} \equiv \text{BSF} \equiv \text{BDF}$).

---

#### 7. VeriSegue: Local RL and Cloud LLM Collaborative Verification Across RISC-V Processors and AI Accelerators
* **Đường dẫn**: [https://arxiv.org/abs/2611.38811v1](https://arxiv.org/abs/2611.38811v1)
* **Tác giả & Tổ chức**: Yiran He, Haihua Shen, Pei Chen, Shan Li, Huawei Li (University of Chinese Academy of Sciences, Inner Mongolia University of Technology, Institute of Computing Technology CAS).
* **Vị trí lấy trong bài báo**:
  * **Section III-A (Decoupled Three-Oracle Gate)**: Phối hợp 3 oracle độc lập (biên dịch $\mathcal{O}_{\text{cc}}$, mô hình tham chiếu $\mathcal{O}_{\text{ref}}$, mô phỏng RTL $\mathcal{O}_{\text{rtl}}$) giữ RTL & waveform cục bộ trong khi tận dụng LLM đám mây có kiểm soát.
  * **Section III-C.1 (Backward RTL Slicing — `BuildFrontier`)**: Nén ngữ cảnh RTL quanh các nhánh điều kiện chưa phủ bằng lát cắt ngược phụ thuộc tín hiệu thay vì đưa toàn bộ file RTL dài vào LLM.
  * **Section III-C.4 (Boundary-Diversified Batching)**: Chống hiện tượng sụp đổ tham số về giá trị mặc định bằng cách sinh tập kịch bản kiểm thử phủ 5 vùng biên (*minimum/zero, interior, mode contrast, upper saturation, edge encoding*).
* **Hiện thực hóa trong hệ thống của nhóm**:
  * **Local–Cloud 3-Oracle Verification:** Kết hợp bộ 3 oracle cục bộ (`SpecAnalyzer` Port Contract + `VerilogLinter` AST + `EDASimulator` ModelSim/Icarus, và `verify_with_truth_oracle()` trong `training/distill_teacher_cot.py`) với Gemini Teacher & Colab SFT/DPO.
  * `agent/tb_generator.py`: Triển khai [`BOUNDARY_REGIONS`](agent/tb_generator.py#L22-L28) (`zero_min`, `interior`, `mode_contrast`, `upper_max`, `signed_edge`), [`_boundary_value()`](agent/tb_generator.py#L231-L270) trên 15 họ mạch 70% + [`generate_generic_tb()`](agent/tb_generator.py#L3159-L3340), kèm báo cáo [`summarize_tb_metrics()`](agent/tb_generator.py#L284-L391).
  * `agent/reflection_loop.py`: Triển khai [`extract_backward_slice()`](agent/reflection_loop.py#L189) (gắn `backward_slice` trong [`diagnose_error()`](agent/reflection_loop.py#L535)).

---

#### 8. CorrectHDL: Agentic HDL Design with LLMs Leveraging High-Level Synthesis as Reference
* **Đường dẫn**: [https://arxiv.org/abs/2511.16395](https://arxiv.org/abs/2511.16395)
* **Tác giả & Tổ chức**: Kangwei Xu, Grace Li Zhang, Ulf Schlichtmann, Bing Li (Technical University of Munich, Technical University of Darmstadt, Technical University of Ilmenau).
* **Vị trí lấy trong bài báo**:
  * **RAG-Based & Rule-Based Syntax Repair / Iterative Repair**: Phân tách và sửa tự động các lỗi cú pháp/biên dịch đặc thù của HDL trước và trong quá trình mô phỏng lặp.
* **Hiện thực hóa trong hệ thống của nhóm**:
  * `agent/reflection_loop.py`: Bổ sung 4 luật sửa cú pháp Verilog-2001 xác định từ các lỗi ModelSim thực tế — [`_repair_int_to_integer()`](agent/reflection_loop.py#L717), [`_repair_duplicate_param_decl()`](agent/reflection_loop.py#L772), [`_repair_wire_to_reg_in_always()`](agent/reflection_loop.py#L855), và [`_repair_guard_undefined_clk()`](agent/reflection_loop.py#L988) — phối hợp cùng các repair cards trong `knowledge_base/reflection_db.json`.

---

#### 9. Evidence-Driven LLM Agent for C-to-Synthesizable-C Conversion and Verification
* **Đường dẫn**: [https://arxiv.org/abs/2606.28409](https://arxiv.org/abs/2606.28409)
* **Tác giả & Tổ chức**: Zhe Zhao, Hongbing Lang, Zhihan Xiao, Luke Ztz Hu, John Imoleayo Adebisi, Songping Mai.
* **Vị trí lấy trong bài báo**:
  * **Log Normalization & Self-Evolving Repair Pool**: Chuẩn hóa thông báo lỗi biên dịch/mô phỏng về dạng chữ ký bất biến và duy trì kho kinh nghiệm sửa lỗi tự tiến hóa từ các lần vá đã được trình mô phỏng xác nhận đạt chuẩn.
* **Hiện thực hóa trong hệ thống của nhóm**:
  * `agent/reflection_loop.py` & `knowledge_base/reflection_db.json`: Chuẩn hóa log ModelSim/Icarus qua [`normalize_error_log()`](agent/reflection_loop.py#L352) & [`extract_error_signature()`](agent/reflection_loop.py#L397); quản lý và tự tiến hóa kho **15 repair cards** qua [`load_repair_cards()`](agent/reflection_loop.py#L414), [`match_repair_cards()`](agent/reflection_loop.py#L437), [`record_verified_repair()`](agent/reflection_loop.py#L472) và [`save_repair_cards()`](agent/reflection_loop.py#L425) trong [`execute_closed_loop_flow()`](agent/reflection_loop.py#L1152).



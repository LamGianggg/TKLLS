# Tổng hợp Kiến trúc `VerilogDB-AI` & Kế hoạch Triển khai Web Sinh Mạch với Camunda trên Máy 16GB RAM

> Tài liệu này tổng hợp toàn bộ kiến trúc `VerilogDB-AI`, cơ sở khoa học từ các bài báo tham khảo, chiến lược phản biện bộ dữ liệu kiểm thử, và lộ trình triển khai ứng dụng Web điều phối bằng **Camunda 7 Run** tối ưu cho cấu hình **16GB RAM**.

---

## 1. Tổng quan Kiến trúc `VerilogDB-AI` (5 Cụm Chức năng)

Hệ thống `VerilogDB-AI` biến mô tả mạch số bằng tiếng Việt/Anh thành mã Verilog chuẩn tổng hợp, kèm testbench, báo cáo mô phỏng và các tệp đồ họa/phần cứng phục vụ Quartus II & ModelSim.

| Cụm | Tên cụm | Thành phần chính | Nhiệm vụ cốt lõi |
|---|---|---|---|
| **Cụm 1** | Tiếp nhận & Phân tích Yêu cầu | `design_contract.py`, `knowledge_matcher.py` | Chuẩn hóa tên module, danh sách cổng I/O (`Chuẩn Cổng I/O`), kiểm tra phạm vi mạch số thuần và trích xuất **Ràng buộc thiết kế** (`contract.json`). Kết nối hai chiều với kho tri thức `VerilogDB` (RAG) để đối chiếu mẫu chuẩn. |
| **Cụm 2** | Sinh Mã Nguồn & Kế hoạch | `design.py`, `local_api.py`, `run_spec2rtl.py`, `rtl_generator.py` | **Luồng chính:** Dùng `Qwen2.5-Coder-7B-Instruct` (`Q4_K_M`, LoRA `rank=24`) sinh `design.v`, `testbench.v`, `constraints.sdc` và `Kế hoạch Thiết kế Trực tiếp`. **Luồng dự phòng:** `run_spec2rtl.py` + `RTLGenerator` / `RTLPortEnforcer` dùng template/rule khi mô hình local quá tải hoặc lỗi. |
| **Cụm 3** | Kiểm tra, Mô phỏng & Sửa lỗi | `verilog_linter.py`, `simulator.py`, `reflection_loop.py` | Kiểm tra cú pháp tĩnh (Lint), chạy mô phỏng ModelSim tạo tệp `.vcd`, so sánh dạng sóng với kỳ vọng. Nếu lỗi, kích hoạt vòng lặp tự sửa tối đa **3 lần**. |
| **Cụm 4** | Tổng hợp Quartus & Xuất Tệp | `synthesis_profiler.py`, `bdf_generator.py`, `vwf_generator.py` | Gọi `quartus_map.exe` CLI để đo tài nguyên phần cứng (LEs, Registers, Fmax). Python tự sinh trực tiếp ký hiệu `.bsf`, sơ đồ khối `.bdf` từ cổng Verilog và dạng sóng `.vwf` từ tệp `.vcd`. |
| **Cụm 5** | Huấn luyện & Flywheel | `training/`, `flywheel.py` | Chắt lọc tri thức từ Gemini Teacher sang mô hình học sinh (`Qwen2.5-Coder-7B` LoRA `rank=24`), ghi nhận các ca thành công/thất bại qua `flywheel.py` để làm giàu kho tri thức cho các vòng cải tiến sau. |

---

## 2. Cơ chế Lọc Phạm vi (Cụm 1) & Các Tệp Đầu ra

- **Kiểm tra phạm vi ở Cụm 1 (`design_contract.py`):**
  - Hệ thống chỉ chấp nhận các thiết kế **mạch số thuần túy** mô tả được bằng Verilog tổng hợp (tổ hợp, tuần tự, FSM, bộ đếm, ALU, FIFO, UART/SPI/I2C cơ bản...).
  - Nếu yêu cầu chứa các yếu tố **tương tự / mixed-signal** (op-amp, nguồn xung, mạch khuếch đại analog, thông số RLC vật lý ngoài miền số) hoặc thiếu thông tin ràng buộc tối thiểu không thể suy diễn an toàn, nhánh kiểm tra trả về `Không hợp lệ -> Từ chối & Dừng` ngay từ đầu để tránh lãng phí tài nguyên sinh mã và mô phỏng.
- **Tạo tệp Quartus II / ModelSim:**
  - Các tệp `.bsf` (Block Symbol File) và `.bdf` (Block Design File) được sinh trực tiếp bằng Python (`bdf_generator.py`) từ cấu trúc cổng I/O đã chuẩn hóa.
  - Tệp `.vwf` (Vector Waveform File) được chuyển đổi trực tiếp từ dữ liệu chuyển trạng thái `.vcd` do ModelSim xuất ra (`vwf_generator.py`).
  - `quartus_map.exe` được gọi qua dòng lệnh (CLI) để tổng hợp logic và lấy số liệu thống kê tài nguyên, không cần mở giao diện nặng của Quartus trong quá trình tự động.

---

## 3. Cơ sở Khoa học, Số liệu Đánh giá & Cách Phản biện

### 3.1. Thông số mô hình và kết quả đo (`training/artifacts/metrics.json`)
- **Mô hình nền:** `qwen2.5-coder-7b-instruct-q4_k_m.gguf` kết hợp LoRA `rank=24`.
- **Tập dữ liệu tinh chỉnh (fine-tune) & kiểm thử:** `300` thiết kế huấn luyện (`train_designs`) và `113` thiết kế kiểm thử (`test_designs`).
- **Độ chính xác ứng viên (`candidate_accuracy`):** tăng từ **80.85%** (`0.80846...`) trước tinh chỉnh lên **99.19%** (`0.99187...`) sau tinh chỉnh.
- **Tài nguyên RAG (`VerilogDB`):** tách biệt hoàn toàn với trọng số LoRA; đóng vai trò cơ sở tri thức tra cứu ngữ nghĩa để cung cấp ngữ cảnh và chuẩn cổng I/O trước khi sinh RTL.

### 3.2. Các bài báo tham khảo nền tảng
1. **Spec2RTL-Agent** (`https://arxiv.org/abs/2506.13905`) — Luồng đa tác tử chuyển đặc tả sang RTL có kiểm chứng và sửa lỗi lặp.
2. **Prompt2Silicon** (`https://arxiv.org/html/2601.13815v1` & `https://github.com/tukl-msd/prompt2silicon`) — Quy trình từ prompt ngôn ngữ tự nhiên đến thiết kế phần cứng kiểm chứng được.
3. **VerilogDB** (`https://arxiv.org/pdf/2507.13369`) — Cơ sở dữ liệu tri thức Verilog phục vụ truy xuất RAG cho bài toán sinh mã phần cứng.
4. **Insights from Verification** (`https://arxiv.org/pdf/2504.15804`, `https://arxiv.org/html/2504.15804v1`) — Tận dụng phản hồi từ quá trình kiểm chứng / testbench để cải thiện chất lượng sinh RTL.
5. **NVIDIA GTC25 Session S72294** (`https://www.nvidia.com/en-us/on-demand/session/gtc25-S72294/`) — Ứng dụng AI/LLM trong tự động hóa thiết kế vi mạch và kiểm chứng phần cứng.

### 3.3. Gợi ý phản biện về số lượng mẫu (300 train / 113 test)
- **Tách bạch vai trò:** `300 / 113` là tập **tinh chỉnh & đánh giá định dạng/ứng viên cho LoRA trên mô hình 7B**, không phải huấn luyện mô hình từ con số 0 (pre-training). Với LoRA `rank=24`, hàng trăm mẫu chất lượng cao đã đủ để căn chỉnh hành vi tuân thủ `Chuẩn Cổng I/O` và cấu trúc RTL.
- **Kiểm chứng chéo thực tế:** Chất lượng đầu ra không chỉ dựa vào xác suất ngôn ngữ mà được bảo chứng bởi **vòng lặp Linter + ModelSim + Quartus synthesis** ở Cụm 3 và Cụm 4 (tương đồng hướng tiếp cận verification-driven trong các bài báo tham khảo).
- **Hướng mở rộng:** Cơ chế `flywheel.py` cho phép tích lũy thêm mẫu thực tế từ quá trình vận hành Web để tiếp tục nâng cấp dữ liệu.

---

## 4. Kiến trúc Web Áp dụng Camunda (Workflow Engine)

**Camunda** đóng vai trò **Workflow Engine** điều phối toàn bộ quy trình sinh mạch dạng **BPMN 2.0**, tách biệt hoàn toàn lớp điều phối trạng thái khỏi các dịch vụ AI/EDA chạy bằng Python.

### 4.1. Luồng BPMN 2.0 đề xuất
```
[Start: Người dùng nhập mô tả trên Web]
   │
   ▼
[Service Task 1: Kiểm tra Phạm vi & Trích xuất Ràng buộc] (Topic: contract-check)
   │
   ▼
<Exclusive Gateway: Hợp lệ?>
   ├── Không hợp lệ ──► [End: Từ chối & Thông báo lý do trên Web]
   │
   ▼ Hợp lệ
[Service Task 2: Truy xuất RAG & Sinh RTL / Kế hoạch] (Topic: rtl-generate)
   │
   ▼
[Service Task 3: Lint + Mô phỏng ModelSim] (Topic: rtl-verify)
   │
   ▼
<Exclusive Gateway: Pass & Vòng lặp <= 3?>
   ├── Fail & retry < 3 ──► [Service Task 4: Phân tích lỗi & Tự sửa] (Topic: rtl-repair) ──► quay lại Task 3
   ├── Fail & retry >= 3 ─► [Service Task: Kích hoạt Fallback / Báo lỗi chi tiết] ──► [End]
   │
   ▼ Pass
[Service Task 5: Tổng hợp Quartus CLI + Xuất .bsf/.bdf/.vwf] (Topic: eda-export)
   │
   ▼
[End: Trả mã Verilog, báo cáo tài nguyên & link tải về Web]
```

### 4.2. Cách kết nối Camunda với `VerilogDB-AI`
- Sử dụng mẫu **External Task Worker**:
  - **Camunda 7 Run** giữ trạng thái tiến trình (`processInstanceId`), xử lý Gateway, retry, timeout và hiển thị trực quan trên **Camunda Cockpit** (rất mạnh khi demo bảo vệ đồ án).
  - **Python Workers** (dùng `camunda-external-task-client-python3`) lắng nghe các `topic` (`contract-check`, `rtl-generate`, `rtl-verify`, `rtl-repair`, `eda-export`) và gọi trực tiếp các hàm hiện có của `VerilogDB-AI`.
  - **Web Frontend / Backend API:** Gửi yêu cầu `POST /engine-rest/process-definition/key/{key}/start` để khởi chạy quy trình, và polling/SSE trạng thái từng bước để hiển thị thanh tiến trình theo thời gian thực cho người dùng.

---

## 5. Kế hoạch Triển khai trên Máy 16GB RAM

### 5.1. Dự toán tiêu thụ RAM (16GB RAM hoàn toàn khả thi nếu tối ưu đúng)

| Thành phần | Ước tính RAM | Ghi chú tối ưu |
|---|---|---|
| Windows + Trình duyệt (1–2 tab) | ~3.0 – 4.0 GB | Đóng IDE nặng, Docker Desktop và các tab thừa khi chạy demo |
| **Camunda 7 Run** + Web API + Python Workers | ~0.5 – 1.0 GB | **Bắt buộc chọn Camunda 7 Run** (JAR nhẹ), **tránh Camunda 8 / Docker** (ngốn thêm 2–4 GB RAM) |
| `llama-server.exe` (`Qwen2.5-Coder-7B Q4_K_M`, `-c 8192`) | ~5.5 – 6.5 GB | Tệp GGUF ~4.68 GB + KV cache `-c 8192`. Nếu có GPU NVIDIA 6–8GB VRAM, bật `--gpu-layers` để giảm tải RAM hệ thống |
| ModelSim + `quartus_map.exe` CLI (chạy theo tác vụ) | ~1.0 – 2.0 GB | Chỉ chạy khi tới bước verify/export rồi giải phóng |
| **Tổng cộng khi vận hành** | **~10.0 – 13.5 GB** | An toàn trong ngưỡng 16GB RAM; nên bật Pagefile Windows tối thiểu 8–16 GB |

### 5.2. Checklist Cấu hình Tối ưu cho Máy 16GB
1. **Không cài Docker Desktop cho Camunda:** Tải trực tiếp **Camunda Platform 7 Run** (chạy bằng Java 11/17, giải nén và chạy `start.bat`).
2. **Xử lý tuần tự ở Worker AI:** Giới hạn worker `rtl-generate` và `rtl-repair` xử lý `maxTasks=1` để không bao giờ nạp trùng 2 phiên bản LLM cùng lúc.
3. **Giữ sẵn luồng dự phòng (`run_spec2rtl.py`):** Nếu máy thiếu RAM đột xuất hoặc `llama-server.exe` quá thời gian chờ, worker tự chuyển sang `run_spec2rtl.py` để quy trình Camunda không bị treo.
4. **Nâng cấp Linter tùy chọn (không ghi đè file gốc):** Có thể tích hợp thêm `VerilogASTLinter` (`pyverilog`) như một bước kiểm tra AST bổ sung trong Cụm 3 và dùng `benchmark_linter.py` để chạy báo cáo đánh giá hàng loạt, giữ nguyên `VerilogDB-AI\agent\verilog_linter.py` làm lớp kiểm tra nền.

### 5.3. Lộ trình Thực hiện Dự kiến

- **Chạy MVP (3 – 5 ngày, hoặc 1 – 2 tuần nếu mới làm quen Camunda):**
  - Ngày 1: Cài Camunda 7 Run, thiết kế sơ đồ `.bpmn` trên Camunda Modeler và deploy lên Engine.
  - Ngày 2–3: Viết Python External Task Workers bọc 5 cụm của `VerilogDB-AI`, test chạy thông luồng qua REST API & Cockpit.
  - Ngày 4–5: Làm giao diện Web đơn giản (nhập mô tả, xem trạng thái bước đang chạy, tải `design.v`, `testbench.v`, `.bdf`, `.vwf`).
- **Hoàn thiện Chuẩn Bảo vệ Đồ án (2 – 3 tuần):**
  - Bổ sung quản lý lịch sử phiên thiết kế, xem trước mã Verilog & báo cáo tài nguyên Quartus ngay trên Web, xử lý timeout/fallback mượt mà và chuẩn hóa kịch bản demo trên Camunda Cockpit.

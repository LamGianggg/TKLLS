# Đánh giá & nâng cấp từ branch `14b-vllm-camunda`

> Ngày thực hiện: 17/12/2026. Nguồn: `origin/14b-vllm-camunda` tại
> `D:\TKLLS-14b-vllm-camunda` (worktree, commit `98ba039`).
> Đích đến: working tree của `main` tại `D:\TKLLS` (chưa commit).

## 1. Quan hệ hai branch

- Hai branch có lịch sử song song từ gốc khác nhau: `main` có 125 commit,
  `14b-vllm-camunda` có 5 commit riêng. Diff tổng `main..14b` tới 604 file,
  2,44 triệu dòng bị xóa phía 14b — tức **14b KHÔNG phải bản mới hơn của main**
  theo nghĩa tiến hóa tuyến tính, và merge trực tiếp sẽ là xung đột quy mô lớn.
- Kết luận: chỉ nên **cherry-pick có chọn lọc** những phần 14b vượt trội.

## 2. So sánh module lõi (số dòng: main / 14b)

| File | main | 14b | Nhận định |
|---|---:|---:|---|
| `agent/knowledge_matcher.py` | 1663 | 479 | main vượt trội (hybrid RRF 4 tín hiệu) — giữ main |
| `agent/tb_generator.py` | 3897 | 1469 | main vượt trội (TB 5 vùng biên) — giữ main |
| `agent/reflection_loop.py` | 1220 | 180 | main vượt trội (repair cards + CorrectHDL) — giữ main |
| `agent/rtl_generator.py` | 2141 | 1848 | main lớn hơn — giữ main |
| `agent/spec_analyzer.py` | 566 | 480 | main lớn hơn — giữ main |
| `agent/simulator.py` | 250 | 128 | main lớn hơn — giữ main |
| `agent/run_spec2rtl.py` | 683 | 551 | main lớn hơn — giữ main |
| `agent/verilog_linter.py` | 302 | **493** | **14b vượt trội → đã port** (mục 3) |
| `camunda_web/worker.py` | 348 | **1303** | 14b lớn hơn (dual-mode vLLM) — chưa port, xem mục 5 |
| `camunda_web/app.py` | 325 | 391 | 14b lớn hơn nhẹ — chưa port, xem mục 5 |
| `models/run_inference.py` | 250 | — | chỉ có ở main |

## 3. Những gì ĐÃ mang về main (đã kiểm thử)

### 3.1 Module mới chỉ có ở 14b (sao chép nguyên vẹn + vá tương thích)

| File mới | Vai trò | Vá tương thích cần làm |
|---|---|---|
| `agent/design.py` (843 d.) | NL → dự án Quartus đã kiểm chứng (CLI tương tác) | — (test đạt ngay) |
| `agent/design_contract.py` (1743 d.) | Biến verification plan thành self-checking bench an toàn (không chạy code tùy ý của model) | — |
| `agent/python_ref_oracle.py` (974 d.) | Oracle tham chiếu Python sandbox: tự tính đầu ra mong đợi thay vì TB tự sinh | cần fixture `benchmarks/veriprefer/nhan_cong_dich_phai_4bit.md` (đã copy) |
| `agent/model_flow.py` (764 d.) | Chạy/so sánh RTL generator với RAG song ngữ + linter + Quartus PPA + port audit | Sửa `retrieve()`: lọc cả `DanhSachMau`+`TeacherMau` rồi `_xay_dung_chi_muc()` dựng lại index; bỏ kwargs lọc reset/sequential khỏi lời gọi `search()` vì đã lọc trước |
| `agent/flywheel.py` (186 d.) | Ghi nhận lượt chạy đã kiểm chứng vào vòng lặp học ngược | — |
| `agent/local_api.py` (245 d.) | Giám sát tiến trình llama.cpp local / Lab GPU API | — |
| `agent/trained_examples.py` (181 d.) | TF-IDF family centroids từ corpus đã kiểm chứng | cần `training/data/train.jsonl` + `training/artifacts/families.json` của 14b (đã copy, ~2,4 MB) |

Kèm theo: 4 test của 14b (`test_design.py`, `test_model_flow.py`,
`test_python_ref_oracle.py`, `test_scenario_suite.py`), fixture
`benchmarks/testbenches/*`, 8 spec mới trong `specs/`
(`popcount8`, `pwm16`, `sat_add8`, ...).

### 3.2 `agent/verilog_linter.py` — nâng cấp từ 14b (302 → ~640 dòng)

- `sanitize_verilog_code(code, normalize_sv=False)`: thêm transpile
  SystemVerilog→Verilog-2001 (typedef enum → localparam+reg, chuẩn hóa khối
  function, kiểu đầu ra trong header hàm).
- Thêm `strip_comments()` và `parse_module_ports()` (phân tích cổng đầy đủ,
  gồm `#(parameter)`, ANSI và Verilog-1995, thay tham số khi tính độ rộng).
- Thêm các mục kiểm tra 3.1–3.9 + mục 4 vào `lint_check`, giữ nguyên ngữ nghĩa
  cũ (`valid` không đổi với mã sạch trước đây):
  - *warnings*: từ khóa SV không tương thích Quartus 13.0sp1, so sánh tràn độ
    rộng vô nghĩa, cổng input treo, cổng không được đọc;
  - *issues* (lỗi cứng): đa nguồn lái (nguyên nhân Quartus Error 10028 từng
    gặp ở `spi_master`/`hamming_7_4_codec`), trùng mã trạng thái FSM, hằng nhị
    phân tràn độ rộng, khớp kiểu reset (sync/async) với contract.
- Kết quả: `test_group3_linter` 5/5, robustness battery 20/20 (không false-positive).

### 3.3 `agent/port_auditor.py` — siết đối soát cổng theo bản 14b

- Chuyển sang dùng `VerilogLinter.parse_module_ports`; đối soát **phân biệt
  hoa/thường** và kiểm tra cả **hướng + độ rộng**, không chỉ tồn tại tên.
- Giữ nguyên extraction BSF/BDF và bảng in của main (đã chứng minh với
  BDFGenerator của main qua robustness battery 20/20).
- Thêm tham số `quiet=False` (model_flow của 14b gọi với `quiet=True`).

### 3.4 `agent/knowledge_matcher.py` — mở rộng chữ ký `search()`

- Nhận thêm `synchronous_reset`, `asynchronous_reset`, `sequential` và lọc hậu
  kỳ trên danh sách xếp hạng (loại mẫu đa cạnh reset khi yêu cầu đồng bộ; loại
  mẫu tổ hợp/tuần tự trái ngược khi caller biết rõ họ mạch).

### 3.5 `knowledge_base/hardware_db.json` — hợp nhất kho tri thức

- main: 711 mẫu · 14b: 3.713 mẫu (định dạng siêu tập, thêm `is_sequential`,
  `reset_type`, `clock_edge`, cờ `iverilog_verified`/`quartus_verified`, `ppa`).
- Đã hợp nhất theo `id`: **4.178 mẫu** — 3.508 mẫu chỉ có ở 14b được thêm vào;
  205 id trùng giữ entry của main và chỉ bổ sung metadata mới của 14b.
- Khôi phục khi cần: `git checkout -- knowledge_base/hardware_db.json`.
- Lưu ý: số liệu RAG benchmark cũ (28 truy vấn) phải chạy lại trên kho mới
  trước khi đưa vào bài báo; ablation phải bật `--decontaminate` vì kho lớn
  làm tăng nguy cơ rò rỉ mẫu trùng với tập test.

### 3.6 Vá hồi quy phát hiện trong quá trình tích hợp

- `RTLPortEnforcer` (phiên trước): rào chắn cổng rác thu hẹp lại — chỉ bỏ qua
  khi danh sách cổng spec trích được bất thường (≤2 cổng/tên ngắn). Nhờ đó
  robustness battery trở lại **20/20** (trước đó 18/20 vì chặn cả trường hợp
  đặt lại tên cổng hợp lệ `clk→clock`) trong khi vẫn bảo vệ được các task
  VerilogEval có spec trích cổng rác.

## 4. Kết quả kiểm thử sau nâng cấp

| Bộ test | Kết quả |
|---|---|
| `agent/test_group3_linter.py` (cũ, của main) | 5/5 PASS |
| `agent/test_robustness_battery.py` (cũ, của main) | 20/20 PASS |
| `agent/test_design.py` (14b) | PASS |
| `agent/test_python_ref_oracle.py` (14b) | 5/5 PASS |
| `agent/test_model_flow.py` (14b) | 6/6 PASS |
| `agent/test_scenario_suite.py` (14b) | 33/33 PASS |
| Ablation harness với golden TB (kiểm thử ở phiên trước) | 6/6 task mẫu PASS@1, không hồi quy |

## 5. Những gì CHƯA mang về (và vì sao)

| Hạng mục | Lý do chưa port |
|---|---|
| Thay thế các file lõi bằng bản 14b (`knowledge_matcher`, `tb_generator`, `reflection_loop`, `simulator`, `spec_analyzer`, `rtl_generator`, `run_spec2rtl`) | Bản main lớn/nhiều tính năng hơn rõ rệt; thay thế sẽ làm mất các số liệu thực nghiệm đã có (benchmark 14B, TB 5 vùng biên, repair cards...) |
| `camunda_web/worker.py` (1303 d.) + `app.py` dual-mode vLLM của 14b | Kiến trúc khác (gọi thẳng model_flow/vLLM thay vì subprocess `run_spec2rtl`); nên port như một đợt nâng cấp riêng kèm kiểm thử web UI, không gộp đợt này |
| `lab_training/` (pipeline train trên Linux GPU: SFT→ORPO→GRPO-RLVR, serve vLLM...) | Trùng lặp chức năng với `training/` (Colab) của main; toàn script bash phục vụ lab GPU riêng, chưa có nhu cầu chạy lại ở thời điểm này |
| `training/data/*.jsonl` (trừ `train.jsonl` cần cho trained_examples), `training/artifacts/*.bin/.gguf`, `lab_training/prepared/*` | Dữ liệu/artifact sinh từ pipeline của 14b; main đã có dataset riêng (SFT 2.724 / DPO 1.794 mẫu). Chỉ mang phần tối thiểu cần cho module được port |
| `agent/test_camunda_web.py`, `agent/test_verilogdb_pipeline.py` | Phụ thuộc các phần chưa port ở trên |

## 6. Đề xuất bước tiếp theo

1. Chạy lại `benchmarks/benchmark_70_rag.py` trên kho 4.178 mẫu để cập nhật số liệu RAG cho bài báo.
2. Chạy ablation thật với `--decontaminate` (bắt buộc với kho lớn) — xem `docs/PAPER_OUTLINE_WORKSHOP.md`.
3. Khi có nhu cầu dùng vLLM/Camunda dual-mode: port `camunda_web/worker.py` + `app.py` của 14b như một đợt riêng, kèm `agent/test_camunda_web.py`.
4. Commit đợt nâng cấp này trên `main` sau khi rà soát `git diff` (đặc biệt `knowledge_base/hardware_db.json` tăng từ 2,4 MB lên ~16 MB).

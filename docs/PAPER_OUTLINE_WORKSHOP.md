# Paper Outline — Workshop Quốc Tế (Spec2RTL Closed-Loop)

> Trạng thái: dàn ý để viết bài + checklist thực nghiệm phải bổ sung trước khi nộp.
> Nguồn số liệu hiện có: `README.md`, `reports/REPORT_14B_TESTBENCH_BENCHMARK.md`,
> `reports/REPORT_70_RAG_BENCHMARK.md`, `training/benchmark_14b_eval_results.json`.
> Script ablation phục vụ dàn ý này: `benchmarks/run_ablation.py`.

## 0. Quyết định khung bài

- **Loại bài:** system/framework paper, 4–6 trang (mẫu IEEE), cho workshop về
  LLM-for-hardware / EDA hoặc demo-track. Không nộp dạng full-paper ở hội nghị
  chính thống khi thực nghiệm còn n=24 — reviewer sẽ reject vì quy mô mẫu.
- **Tiêu đề chính (đề xuất):**
  *Closed-Loop Spec-to-RTL Generation for Commodity Digital Blocks from
  Vietnamese Natural-Language Specifications: Hybrid RAG, Distilled LLMs,
  and EDA-in-the-Loop Repair*
- **Câu chuyện 1 dòng (abstract mở đầu):** Các hệ thống sinh RTL bằng LLM hiện
  dừng ở "sinh code"; bài này trình bày hệ thống chạy khép kín hoàn toàn cục bộ
  từ đặc tả tiếng Việt → RTL tổng hợp được → kiểm chứng bằng EDA thật
  (linter + ModelSim + Quartus), với cơ chế tự sửa từ log lỗi, cho nhóm khối
  hạ tầng phổ thông chiếm ~70% thiết kế thường gặp.

## 1. Abstract (150–200 chữ, viết cuối cùng)

- [ ] Vấn đề: khoảng cách giữa spec tự nhiên (đặc biệt tiếng Việt, không dấu)
  và RTL đúng/chạy được/tổng hợp được.
- [ ] Hệ thống: 4 giai đoạn (phân tích+guard → RAG+distilled LLM → 3-oracle
  verification → reflection/repair → đóng gói Quartus).
- [ ] Kết quả headline: lấy số từ **bảng ablation** (mục 5.2 bên dưới), không
  dùng số 26-task cũ làm headline nếu ablation trên 30 bài held-out cho số khác.
- [ ] Giới hạn nêu ngắn: khối commodity ≤ đơn module, Verilog-2001.

## 2. Introduction

- [ ] Bối cảnh: LLM sinh HDL tiến bộ nhưng "compile-pass ≠ functional-pass ≠
  synthesizable"; đặc tả thực tế tiếng Việt hầu như không có trong benchmark.
- [ ] Khoảng trống: Spec2RTL-Agent [1], CorrectHDL [2], VeriSegue [3],
  Evidence-Driven Agent [4] — mỗi bài lấp một mắt xích, chưa bài nào đóng gói
  local end-to-end kèm artifact Quartus (BDF/VWF/BSF) cho người dùng VN.
- [ ] Đóng góp (3 gạch đầu dòng, viết trung thực mức "integration + adaptation"):
  1. Pipeline khép kín local: guard miền + port-contract cho spec VN/EN.
  2. Hybrid RAG đa tín hiệu (BM25 + 3-gram + vector, RRF) trên kho 2.348 mẫu
     (711 hardware_db + 1.637 teacher-distilled đã Truth-Oracle lọc).
  3. Evidence-driven reflection bằng repair cards tự tiến hóa + luật sửa
     Verilog-2001 xác định, chấm bằng ModelSim thật; xuất artifact Quartus hoàn chỉnh.
- [ ] Roadmap đoạn cuối.

## 3. Related Work (bắt buộc có bảng so sánh)

Bảng 1 so sánh tối thiểu 5 hệ thống: Spec2RTL-Agent [1], CorrectHDL [2],
VeriSegue [3], Evidence-Driven [4], RTLLM framework / VeriPrefer (đối chứng),
và hệ thống này. Cột: input spec | biểu diễn trung gian | oracle/chấm điểm |
cơ chế sửa lỗi | tổng hợp FPGA | ngôn ngữ spec | chạy local hoàn toàn?

| Hệ | Trung gian | Oracle | Sửa lỗi | FPGA artifact |
|---|---|---|---|---|
| Spec2RTL-Agent [1] | C++→HLS | mô phỏng HLS | reflection đa tác tử | không |
| CorrectHDL [2] | HLS reference | differential vs HLS | RAG sửa cú pháp | không |
| VeriSegue [3] | kiểm chứng RISC-V | local RL + cloud LLM | guided rollout | không |
| Evidence-Driven [4] | C→HLS-C | formal+bộ kiểm chứng | repair theo bằng chứng log | một phần |
| **Bài này** | **Verilog trực tiếp** | **linter+ModelSim+Quartus** | **repair cards + luật xác định** | **có (.qpf/.bsf/.bdf/.vwf)** |

## 4. System Design

### 4.1 Tổng quan + Hình 1 (vẽ lại mới, KHÔNG dùng Fig.3 "adapted" có sẵn để nộp)
- [ ] 5 cụm: (1) Spec & Port Analyzer + Domain/30% Guard, (2) Hybrid RAG →
  Implementation Plan (port contract), (3) Sinh RTL (distilled Qwen + port
  enforcer + fallback), (4) Kiểm chứng 3-oracle (AST linter lỗi latch/dangling/
  race; ModelSim compile+simulate với self-check TB 5 vùng biên; port audit
  spec≡RTL≡BSF≡BDF), (5) Reflection (chuẩn hóa log → chữ ký lỗi → backward
  slice → khớp repair card/luật → tối đa 3 vòng) → Quartus đóng gói + nạp ngược DB.
- [ ] Hình 1: ảnh chụp màn hình Quartus mở `.bdf` + `.vwf` của 1 mạch mẫu (minh chứng artifact).

### 4.2 Phân tích đặc tả & guard
- Chuẩn hóa tiếng Việt không dấu; bóc cổng 3 tầng; cổng hợp đồng bất biến.
- Guard: OUT_OF_SCOPE (analog/AMS, high-speed PHY, phi kỹ thuật) và
  ARCHITECTURAL_BOUNDARY (30% SoC/AI — yêu cầu tách khối 70%).

### 4.3 Hybrid RAG
- 4 tín hiệu: từ điển khái niệm + BM25 + char 3-gram Jaccard + semantic vector
  (fastembed/Gemini cache → fallback TF-IDF+SVD), trộn RRF, top-2, ≤45 dòng/mẫu, ngưỡng 0,28.
- Số đã có: benchmark 28 truy vấn né-keyword (14 VN + 14 EN) — hybrid MRR@3
  0,6548 tốt nhất toàn cục nhưng tiếng Việt yếu hơn keyword (negative result,
  phân tích nguyên nhân ở mục Discussion).

### 4.4 Sinh RTL
- Teacher distillation offline: Gemini sinh CoT + Verilog-2001, lọc 3 tầng
  Truth Oracle (port match → linter → ModelSim), 1 vòng self-correction tạo
  cặp DPO thật; SFT LoRA r=16 rồi DPO β=0,1 trên Qwen2.5-Coder.
- `RTLPortEnforcer`: ép header khớp port contract 100%.
- Fallback `RTLGenerator` theo họ mạch khi model không khả dụng (phải ghi rõ
  trong bài: fallback là template-based, không tính là kết quả của LLM).

### 4.5 Testbench phân vùng biên 5 vùng
- zero_min / interior / mode_contrast / upper_max / signed_edge; scoreboard +
  watchdog; 15 bộ sinh chuyên biệt theo họ mạch 70% + nhánh generic.
- Số đã có: 22/24 TB phủ 5/5 (95,8%), 168 kịch bản, 136 PASS/17 FAIL assertions.

### 4.6 Reflection & repair
- Chuẩn hóa log → error signature (độc lập đường dẫn/dòng) → backward RTL slice
  (≤3 hops) → khớp 15 repair cards trong `reflection_db.json` (có `success_count`,
  tự ghi nhận khi vá thành công) + 4 luật Verilog-2001 xác định
  (int→integer, trùng parameter, wire trong always, guard `always @(posedge clk)`
  khi không có clk). Tối đa 3 vòng.

## 5. Evaluation

### 5.1 Thiết lập (viết lại cho chuẩn reviewer)
- [ ] Nêu rõ tập test, nguồn gốc, và **decontamination**: loại khỏi RAG/train
  mọi module trùng tên hoặc tương đồng cao với bài test; báo cáo số mẫu loại.
- [ ] Nêu prompt cố định chung, nhiệt độ sinh, số vòng reflection, phiên bản
  ModelSim/Quartus, phần cứng chạy.
- [x] **Quan trọng:** phân biệt 2 chế độ chấm — (a) golden TB của benchmark,
  (b) self-generated TB. Kết quả chính của bài phải dùng (a); (b) chỉ là phân
  tích phụ. ĐÃ LÀM: golden TB upstream cho đủ 30/30 task nằm ở
  `data/golden_tb/` (gồm cả file dữ liệu `$readmemh` cho 3 TB RTLLM), kèm
  `MANIFEST.json` ghi commit upstream. Harness đã kiểm chứng bằng golden RTL:
  **30/30 PASS@1** trên 30 task (chạy thử `--backend pregenerated`, cấu hình A_base).

### 5.2 Bảng 2 — Ablation (BẮT BUỘC, script `benchmarks/run_ablation.py`)
4 cấu hình tăng dần trên cùng tập held-out:

| Cấu hình | Base LLM | Distilled SFT+DPO | +Hybrid RAG | +PortEnforcer+Linter | +Reflection ≤3 |
|---|---|---|---|---|---|
| A. Base | ✓ | | | ✓ | |
| B. Distilled | | ✓ | | ✓ | |
| C. +RAG | | ✓ | ✓ | ✓ | |
| D. Full | | ✓ | ✓ | ✓ | ✓ |

Chỉ số mỗi cấu hình: Valid extraction %, **Pass@1 %**, **Final Pass %**,
Compile-pass %, Lint-clean %, thời gian TB/trung vị. Nguồn hiện có thay thế tạm:
bảng 26-task (Pass@1 66,7% → Final 70,8%) — chỉ dùng khi ablation chưa chạy xong.

### 5.3 Bảng 3 — Kết quả theo nhóm mạch (dùng bảng 26-task hiện có)
Basic/Combinational/Sequential/Memory/Peripheral/Security/Clock + guard 2/2.
Phân tích 7 bài FAIL theo 3 nguyên nhân gốc (lỗi logic model; tương tác
SpecAnalyzer↔PortEnforcer; lệch phân loại TB) — đây là đoạn "failure analysis"
có giá trị nhất bài, giữ nguyên số liệu thật kể cả các điểm xấu
(0 LE/0 FF của uart_tx/gpio_port, 2 mạch Q-Est fallback).

### 5.4 RAG retrieval (dùng báo cáo 28 truy vấn hiện có)
Keyword vs BM25 vs Hybrid vs Vector: Recall@1/3, MRR — tách theo ngôn ngữ.

### 5.5 Tài nguyên FPGA
LE/FF của các mạch PASS trên Cyclone II bằng `quartus_map` thật; ghi rõ mạch
nào là ước lượng tĩnh (Q-Est) — không gộp chung không chú thích.

## 6. Discussion & Limitations (viết thẳng, reviewer thích hơn là giấu)
- [ ] Chỉ khối commodity đơn-module; chưa xử lý SoC ghép khối (guard chủ động từ chối).
- [ ] Reflection mới cứu được +1/24 bài trong đợt 14B — hiệu quả khiêm tốn, cần ablation để khẳng định.
- [ ] RAG tiếng Việt với backend LSA offline kém keyword; cần embedding đa ngữ.
- [ ] TB tự sinh có rủi ro xác nhận chéo (self-confirmation) — đã đối chiếu bằng golden TB ở ablation.
- [ ] Lỗi parser cổng (signed/parameter) là giới hạn kỹ thuật cụ thể, kèm hướng sửa.
- [ ] Camunda web app: chỉ nhắc như kênh triển khai workflow ở appendix, không đưa vào đóng góp khoa học chính.

## 7. Conclusion
- [ ] Tóm lại đóng góp + kết quả ablation + hướng mở rộng (ghép khối 30% theo
  từng khối 70%, SystemVerilog, thêm ngôn ngữ spec khác).

## Tài liệu tham khảo tối thiểu
1. Yu et al., *Spec2RTL-Agent*, arXiv:2506.13905.
2. Xu et al., *CorrectHDL*, arXiv:2511.16395.
3. *VeriSegue: Local RL and Cloud LLM Collaborative Verification*, arXiv:2611.38811.
4. *Evidence-Driven LLM Agent for C-to-Synthesizable-C Conversion*, arXiv:2606.28409.
5. VerilogEval (NVIDIA), RTLLM (HKUST), VeriPrefer — benchmark nền.
6. VerilogDB, arXiv:2507.13369 — nguồn dữ liệu distillation.
7. Qwen2.5-Coder; BM25/RRF; Quartus II & ModelSim (công cụ).

## Checklist trước khi nộp (đánh dấu khi xong)
- [ ] Chạy ablation 4 cấu hình bằng golden TB → Bảng 2 có số thật.
- [ ] Báo cáo decontamination (script trong `run_ablation.py` có cờ `--decontaminate`).
      Đã kiểm thử: trên 1 task mẫu loại được 1 mẫu teacher trùng — leakage là có thật, phải chạy lọc trên toàn bộ 30 task.
- [x] Đã sửa khi kiểm thử script: extractor lấy tới `endmodule` cuối (giữ module con
      như add8/add4/add2/add1), `RTLPortEnforcer` bỏ qua header không-ANSI và header
      khi cổng spec trích được không giao với cổng RTL (lỗi SpecAnalyzer trích cổng
      rác "t" từ văn bản tiếng Việt). Ghi các sửa chữa này vào mục Implementation
      như guard an toàn, không phải Limitations.
- [ ] Sửa parser `signed`/`parameter` trong SpecAnalyzer/PortEnforcer, chạy lại 7 bài FAIL.
- [ ] Thống nhất mọi con số giữa README/báo cáo/bài (hiện còn lệch: 104 vs 1.637 mẫu teacher do HANDOFF cũ).
- [ ] Vẽ lại Hình 1 riêng; chụp artifact Quartus thật cho Hình 2.
- [ ] Ẩn danh cho double-blind nếu venue yêu cầu (bỏ link repo có tên cá nhân ở bản nộp, để supplementary nặc danh).
- [ ] Kiểm tra `.env`/API key không nằm trong bản nộp; mọi đường dẫn tuyệt đối trong log được làm sạch.

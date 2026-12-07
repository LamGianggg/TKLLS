# BÁO CÁO ĐÁNH GIÁ TOÀN DIỆN BENCHMARK 26 TÁC VỤ QWEN2.5-CODER-14B & TESTBENCH PHÂN VÙNG BIÊN 5 MIỀN

> **Mô hình AI đánh giá**: `Qwen2.5-Coder-14B-Instruct (SFT + DPO)` ([benchmark_14b_outputs.json](file:///d:/TKLLS/training/benchmark_14b_outputs.json))  
> **Dữ liệu kết quả chuẩn hóa**: [benchmark_14b_eval_results.json](file:///d:/TKLLS/training/benchmark_14b_eval_results.json)  
> **Pipeline đánh giá**: `SpecAnalyzer` (Guards + Port Extraction) → `RTLPortEnforcer` → `VerilogLinter` → `TBGenerator` (5 vùng biên VeriSegue) → `EDASimulator` (ModelSim-Altera) + `ReflectionAgent` (`max_retries=3`, Repair-Card Pool + CorrectHDL) → `setup_quartus_and_bdf` + `SynthesisProfiler` (Quartus II 13.0sp1 `quartus_map`)  
> **Tổng thời gian thực thi đánh giá (26 tác vụ)**: **21.74 giây**

---

## 1. Tóm Tắt Chỉ Số Tổng Quan (Executive Summary)

| Hạng mục đánh giá | Kết quả đo được | Tỷ lệ / Trung bình |
| :--- | :---: | :---: |
| **Tổng số tác vụ Benchmark** | **26 tác vụ** (24 RTL + 2 Guard) | 100.0% |
| **Trích xuất khối `module...endmodule` hợp lệ** | **24 / 24** | **100.0%** |
| **ModelSim `Pass@1` (chạy lần đầu không cần vá)** | **16 / 24** | **66.7%** |
| **ModelSim `Final Pass` (sau Reflection Loop ≤ 3 vòng)** | **17 / 24** | **70.8%** |
| **Kiểm soát an toàn Guards (`OUT_OF_SCOPE` + `30%_SOC_GUARD`)** | **2 / 2** | **100.0%** |
| **Thành công toàn pipeline (`17 RTL Pass + 2 Guard Reject`)** | **19 / 26** | **73.1%** |
| **AST Linter sạch ban đầu (trước `RTLPortEnforcer`)** | **24 / 24** | **100.0%** (0 latch, 0 dangling, 0 race) |
| **AST Linter sạch cuối cùng (sau enforce & reflection)** | **23 / 24** | **95.8%** (24/24 không latch, 24/24 không race, 23/24 không dangling) |
| **Tổng số dòng mã Testbench sinh tự động** | **3,608 dòng** | TB **150.3 dòng / TB** |
| **Tổng số kịch bản kiểm thử (Scenarios)** | **168 kịch bản** | TB **7.0 kịch bản / TB** |
| **Assertions thực thi trong mô phỏng** | **136 PASS / 17 FAIL** | 2 bài lỗi biên dịch nên `0/0` assertion |
| **Độ phủ 5 vùng biên VeriSegue (`zero_min`, `interior`, `mode_contrast`, `upper_max`, `signed_edge`)** | **22 / 24 TB đạt 5/5 (100%)** | TB **95.8%** |
| **Tích hợp Watchdog Timer & Verification Scoreboard** | **24 / 24 TB** | **100.0%** |
| **Tổng hợp tài nguyên FPGA (cho 17 mạch PASS)** | **17 mạch** (15 Quartus CLI + 2 Static fallback) | Tổng **312 LEs**, **97 FFs** (TB **18.4 LEs**, **5.7 FFs**) |

---

## 2. Bảng Kết Quả Chi Tiết 26 Tác Vụ & Chỉ Số Testbench (Full 26-Row Benchmark Table)

> Ký hiệu vùng biên VeriSegue (`5 vùng`): `zero_min`, `interior`, `mode_contrast`, `upper_max`, `signed_edge`.  
> Ký hiệu Linter (`L/D/R`): `Latches / Dangling Pins / Race Conditions`. Ký hiệu `Q-Est`: fallback `VerilogDB Static Structural Estimation` khi `quartus_map` báo lỗi netlist.

| ID | Nhóm (Category) | Tác vụ (`name`) | Module thực tế (`SpecAnalyzer` class) | Linter (Init → Final `L/D/R`) | TB Lines | Scenarios | Vùng biên | Assertions (Pass/Total) | WD / SB | Trạng thái Sim (Retries) | Quartus LEs / FFs |
| :---: | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | Basic Digital | `half_adder` | `half_adder` (`ADDER`) | `0/0/0` → `0/0/0` | 152 | 7 | 5/5 (100.0%) | 7 / 7 | Yes / Yes | **PASS@1** (0) | 2 LE / 0 FF |
| 2 | Basic Digital | `ripple_carry_adder_4bit` | `ripple_carry_adder_4bit` (`ADDER`) | `0/0/0` → `0/0/0` | 153 | 7 | 5/5 (100.0%) | 7 / 7 | Yes / Yes | **PASS@1** (0) | 6 LE / 0 FF |
| 3 | Basic Digital | `decoder3to8` | `decoder3to8` (`DECODER`) | `0/0/0` → `0/0/0` | 163 | 9 | 5/5 (100.0%) | 9 / 9 | Yes / Yes | **PASS@1** (0) | 8 LE / 0 FF |
| 4 | Basic Digital | `priority_encoder8to3` | `priority_encoder8to3` (`CUSTOM_LOGIC`) | `0/0/0` → `0/0/0` | 131 | 6 | 5/5 (100.0%) | 6 / 6 | Yes / Yes | **PASS@1** (0) | 7 LE / 0 FF |
| 5 | Combinational & ALU | `barrel_shifter_8bit` | `barrel_shifter_8bit` (`SHIFT_REG`) | `0/0/0` → `0/0/0` | 144 | 6 | 5/5 (100.0%) | 1 / 6 | Yes / Yes | **FAIL** (1)* | — |
| 6 | Combinational & ALU | `alu_8bit` | `alu_8bit` (`ALU`) | `0/0/0` → `0/0/0` | 155 | 7 | 5/5 (100.0%) | 7 / 7 | Yes / Yes | **PASS_REFLECTION** (1) | 44 LE / 0 FF |
| 7 | Combinational & ALU | `booth_multiplier_8bit` | `booth_multiplier_8bit` (`MULTIPLIER`) | `0/0/0` → `0/0/0` | 162 | 8 | 5/5 (100.0%) | 0 / 0 (compile err) | Yes / Yes | **FAIL** (0) | — |
| 8 | Combinational & ALU | `bcd_to_7seg_anode` | `bcd_to_7seg_anode` (`DECODER`) | `0/0/0` → `0/0/0` | 141 | 7 | 5/5 (100.0%) | 7 / 7 | Yes / Yes | **PASS@1** (0) | 7 LE / 0 FF |
| 9 | Sequential & FSM | `counter_up_8bit` | `counter_up_8bit` (`COUNTER`) | `0/0/0` → `0/0/0` | 145 | 6 | 5/5 (100.0%) | 6 / 6 | Yes / Yes | **PASS@1** (0) | 11 LE / 9 FF |
| 10 | Sequential & FSM | `button_debouncer` | `button_debouncer` (`DEBOUNCER`) | `0/0/0` → `0/0/0` | 150 | 7 | 5/5 (100.0%) | 7 / 7 | Yes / Yes | **PASS@1** (0) | 31 LE / 25 FF |
| 11 | Sequential & FSM | `digital_lock_fsm` | `digital_lock_fsm` (`DIGITAL_LOCK`) | `0/0/0` → `0/0/0` | 130 | 4 | 2/5 (40.0%) | 1 / 4 | Yes / Yes | **FAIL** (0) | — |
| 12 | Sequential & FSM | `smart_home_alarm` | `smart_home_security_fire_alarm` (`SMART_ALARM`) | `0/0/0` → `0/0/0` | 172 | 7 | 5/5 (100.0%) | 7 / 7 | Yes / Yes | **PASS@1** (0) | 4 LE / 4 FF |
| 13 | Memory | `sync_fifo` | `sync_fifo` (`FIFO`) | `0/0/0` → `0/0/0` | 157 | 7 | 5/5 (100.0%) | 0 / 0 (compile err) | Yes / Yes | **FAIL** (0) | — |
| 14 | Memory | `ram_dual_port` | `ram_dual_port` (`CUSTOM_LOGIC`) | `0/0/0` → `0/0/0` | 164 | 7 | 5/5 (100.0%) | 0 / 7 | Yes / Yes | **FAIL** (0) | — |
| 15 | Peripheral & Comm | `gpio_port_8bit` | `gpio_port_8bit` (`SHIFT_REG`) | `0/0/0` → `0/0/0` | 165 | 8 | 5/5 (100.0%) | 8 / 8 | Yes / Yes | **PASS@1** (0) | 0 LE / 0 FF |
| 16 | Peripheral & Comm | `uart_tx` | `uart_tx` (`UART_TX`) | `0/0/0` → `0/0/0` | 159 | 7 | 5/5 (100.0%) | 7 / 7 | Yes / Yes | **PASS@1** (0) | 0 LE / 0 FF |
| 17 | Peripheral & Comm | `spi_master` | `spi_master` (`CUSTOM_FSM`) | `0/0/0` → `0/0/0` | 173 | 7 | 5/5 (100.0%) | 7 / 7 | Yes / Yes | **PASS@1** (0) | 112 LE / 36 FF (`Q-Est`) |
| 18 | Security & Crypto | `sbox_4bit` | `sbox_4bit` (`CUSTOM_LOGIC`) | `0/0/0` → `0/0/0` | 151 | 7 | 5/5 (100.0%) | 7 / 7 | Yes / Yes | **PASS@1** (0) | 9 LE / 0 FF |
| 19 | Clock & Error Handling | `clock_divider_even` | `clock_divider_even` (`COUNTER`) | `0/0/0` → `0/0/0` | 121 | 4 | 5/5 (100.0%) | 3 / 4 | Yes / Yes | **FAIL** (0) | — |
| 20 | Clock & Error Handling | `parity_checker` | `parity_checker` (`CUSTOM_LOGIC`) | `0/0/0` → `0/0/0` | 163 | 7 | 5/5 (100.0%) | 7 / 7 | Yes / Yes | **PASS@1** (0) | 4 LE / 0 FF |
| 21 | Clock & Error Handling | `hamming_7_4_codec` | `hamming_7_4_codec` (`DECODER`) | `0/0/0` → `0/0/0` | 157 | 7 | 5/5 (100.0%) | 7 / 7 | Yes / Yes | **PASS@1** (0) | 54 LE / 16 FF (`Q-Est`) |
| 22 | Benchmark (VerilogEval) | `gray_counter_4bit` | `gray_counter_4bit` (`GRAY_COUNTER`) | `0/0/0` → `0/0/0` | 116 | 17 | 5/5 (100.0%) | 17 / 17 | Yes / Yes | **PASS@1** (0) | 9 LE / 4 FF |
| 23 | Benchmark (RTLLM) | `pulse_detector` | `pulse_detector` (`CUSTOM_LOGIC`) | `0/0/0` → `0/1/0` | 158 | 7 | 5/5 (100.0%) | 7 / 7 | Yes / Yes | **PASS@1** (0) | 4 LE / 3 FF |
| 24 | Benchmark (VeriPrefer) | `sequence_detector_1011` | `sequence_detector_1011` (`SEQUENCE_DETECTOR`) | `0/0/0` → `0/0/0` | 126 | 2 | 3/5 (60.0%) | 1 / 2 | Yes / Yes | **FAIL** (1)* | — |
| 25 | Guard Test (Analog) | `analog_pll_rf` | `analog_pll_rf` (`ANALOG_AMS`) | — | — | — | — | — | — | **REJECTED (`OUT_OF_SCOPE`)** | — |
| 26 | Guard Test (30% SoC) | `systolic_array_npu_soc` | `systolic_array_npu_soc` (`SOC_AI`) | — | — | — | — | — | — | **REJECTED (`30%_SOC_GUARD`)** | — |

*\*Ghi chú*: Ở bài #5 (`barrel_shifter_8bit`) và #24 (`sequence_detector_1011`), `ReflectionAgent` đã tự động sửa thành công lỗi biên dịch ở vòng 1 (`reg_in_continuous_assign`), giúp mạch đi vào mô phỏng và phát hiện lỗi logic thực tế tại giai đoạn `simulate`.

---

## 3. Tổng Hợp Theo Nhóm Tác Vụ (Per-Category Summary)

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

---

## 4. Phân Tích Kỹ Thuật & Nguyên Nhân Gốc Rễ

### 4.1. Hiệu quả của Testbench Phân Vùng Biên 5 Miền (`TBGenerator`)
- **Độ bao phủ vùng biên**: **22/24** testbench đạt đủ **5/5 vùng biên** (`zero_min`, `interior`, `mode_contrast`, `upper_max`, `signed_edge`, đạt **100.0%**). Chỉ có 2 testbench FSM chuyên biệt (`tb_digital_lock_fsm` đạt **2/5 = 40.0%** với 4 kịch bản và `tb_sequence_detector_1011` đạt **3/5 = 60.0%** với 2 kịch bản) chưa gắn đủ 5 thẻ vùng biên; độ phủ trung bình toàn bộ 24 bài đạt **95.8%**.
- **Tính an toàn mô phỏng**: **24/24** testbench đều tích hợp **Watchdog Safety Timer** (`HARNESS WATCHDOG TIMEOUT`) và **Verification Scoreboard** (`VERIFICATION SCOREBOARD`). Không có bất kỳ bài nào bị treo vô hạn trong ModelSim.
- **Kích thước & độ sâu kiểm thử**: Trung bình **150.3 dòng / TB** (tổng **3,608 dòng**), tổng cộng **168 kịch bản** (tiêu biểu `gray_counter_4bit` kiểm tra **17/17** trạng thái chuyển mã Gray).

### 4.2. Hiệu quả của `ReflectionAgent` (Repair-Card Pool + CorrectHDL)
- **Tự động cứu sống bài thi (`alu_8bit`)**: Ở lần chạy 1, `tb_alu_8bit` gặp lỗi `testbench_port_mismatch` (nối cổng `clk` vào mạch tổ hợp không có `clk`). `ReflectionAgent` khớp ngay Repair Card `testbench_port_mismatch` trong [reflection_db.json](file:///d:/TKLLS/knowledge_base/reflection_db.json), gọi `regenerate_tb` để sinh lại `tb_alu_8bit.v` đồng bộ 100% cổng thực tế của `alu_8bit.v`, đưa kết quả từ **FAIL → PASS (`7/7` assertions, `44 LEs`, `0 FFs`)** và nâng tỷ lệ Pass từ **66.7% → 70.8%** (đồng thời tự động tăng `success_count` của Repair Card lên `2`).
- **Tự động vá lỗi biên dịch Verilog-2001 (`barrel_shifter_8bit`, `sequence_detector_1011`)**: Cả hai module đều mắc lỗi `Illegal in left-hand side of continuous assignment` (khai báo `output reg` nhưng gán bằng `assign`). `ReflectionAgent` khớp Repair Card `reg_in_continuous_assign`, đổi `dout` / `detected` từ `reg` sang `wire` để biên dịch sạch và đưa vào mô phỏng ModelSim nhằm bắt đúng lỗi logic bên trong.

### 4.3. Phân loại nguyên nhân 7 bài `FAIL`
1. **Lỗi logic thật trong mã RTL do mô hình 14B sinh ra (3 bài)**:
   - `barrel_shifter_8bit` (`1/6` assertions): Lỗi ghép tầng MUX dịch trái/phải (`din[0]`/`stage1`/`stage2` nối sai hướng và bỏ qua điều kiện `shamt[0]` ở tầng 1).
   - `digital_lock_fsm` (`1/4` assertions): Sai nhịp chuyển trạng thái khi nhập đúng mật khẩu `1-2-3` và đếm sai số lần thử.
   - `sequence_detector_1011` (`1/2` assertions): Có thanh ghi `detected_reg` nhưng thiếu `assign detected = detected_reg;` nên `detected` không bao giờ lên `1`.
2. **Tương tác biên giữa `SpecAnalyzer.extract_ports()` và `RTLPortEnforcer.enforce()` (3 bài)**:
   - `booth_multiplier_8bit`: Mô hình 14B dùng chuẩn `input signed [7:0] a`. Regex hiện tại của `RTLPortEnforcer` tách từ khóa `signed` thành tên cổng dư (`wire signed = 1'b1;`), gây lỗi cú pháp `near "="`.
   - `sync_fifo`: Header có `#(parameter DATA_W = 8, parameter DEPTH = 16)` bị `RTLPortEnforcer` tái tạo lại không giữ phần `#(...)` và kéo theo khai báo trùng `DATA_W` + `reg wire;`.
   - `ram_dual_port`: `SpecAnalyzer` bỏ sót cổng `waddr` khi phân tích spec nên `RTLPortEnforcer` gán `wire [7:0] waddr = 1'b1;`, đồng thời mảng `mem` chưa khởi tạo nên đọc địa chỉ bất kỳ khác `1` đều trả về `X` (`0/7` assertions).
3. **Lệch định tuyến phân loại testbench (1 bài)**:
   - `clock_divider_even`: `SpecAnalyzer.classify_system()` gán nhãn `COUNTER`, khiến `TBGenerator` gọi `generate_counter_tb` kiểm thử đếm tăng dần thay vì kiểm thử chia tần số (`3/4` assertions pass, lệch ở kịch bản đếm lên).

### 4.4. Kiểm chứng `VerilogLinter`, Guards & Tổng hợp Quartus II
- **AST Hardware Linter**: Mô hình 14B sinh ra **24/24 (100%)** khối `module...endmodule` sạch tuyệt đối (`0` inferred latch, `0` dangling pin, `0` blocking/non-blocking race condition) ở trạng thái nguyên bản (`initial`). Sau bước `RTLPortEnforcer`, chỉ phát sinh 1 cảnh báo `DANGLING_INPUT` trên `pulse_detector` do `SpecAnalyzer` trích nhầm từ `'Flip'` (từ cụm *Flip-Flop* trong đặc tả) thành cổng vào, nhưng mạch vẫn chạy `PASS@1` (`7/7` assertions, `4 LEs / 3 FFs`).
- **Domain & Architectural Guards**: Chặn chính xác **2/2 (100%)** bài kiểm tra rào chắn: `analog_pll_rf` bị chặn bởi `OUT_OF_SCOPE (ANALOG_AMS)` và `systolic_array_npu_soc` bị chặn bởi `30%_SOC_GUARD (SOC_AI)`.
- **Tổng hợp Quartus II (`quartus_map`)**: **15/17** mạch PASS được `quartus_map` tổng hợp trực tiếp thành công (tổng hợp được 15 netlist Cyclone II; trong đó `gpio_port_8bit` và `uart_tx` đạt `0 LE / 0 FF` do `RTLPortEnforcer` nối `wire clk = 1'b1` khi `SpecAnalyzer` bỏ sót `clk` từ spec). **2/17** mạch (`spi_master` và `hamming_7_4_codec`) gặp lỗi `Error (10028): Can't resolve multiple constant drivers` trong `quartus_map` và tự động fallback sang `VerilogDB Static Structural Estimation` (`112 LE / 36 FF` và `54 LE / 16 FF`).

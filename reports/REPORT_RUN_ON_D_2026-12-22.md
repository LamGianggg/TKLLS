# Báo cáo chạy toàn trình trên ổ D — Spec2RTL (D:\TKLLS)

- Thời gian: 2026-12-22T10:03:06
- Python: C:\Users\VJU-231101xx\AppData\Local\Programs\Python\Python313\python.exe
- Máy: Windows, GPU RTX 3050 8GB (nvidia-smi), Quartus/ModelSim tại D:\luan_ly_so

| Bước | Exit | Thời gian (s) | Log |
|---|---|---|---|
| eda_finder | 0 | 0.0 | reports/run_on_D_logs/eda_finder.log |
| test_group3_linter | 0 | 0.0 | reports/run_on_D_logs/test_group3_linter.log |
| test_robustness_battery | 0 | 12.2 | reports/run_on_D_logs/test_robustness_battery.log |
| run_spec2rtl_specs/c.txt | 0 | 9.2 | reports/run_on_D_logs/run_spec2rtl_specs_c.txt.log |
| benchmark_week2 | 0 | 19.2 | reports/run_on_D_logs/benchmark_week2.log |
| benchmark_70_rag | 0 | 28.1 | reports/run_on_D_logs/benchmark_70_rag.log |

## Chi tiết đuôi log

### eda_finder (rc=0)
```text

```

### test_group3_linter (rc=0)
```text
================================================================================
      KIỂM TRA TỰ ĐỘNG BỘ PHÂN TÍCH TĨNH AST NHÓM 3 (PONYTAIL MODE)            
================================================================================
[PASS] Test 1: Clean Counter 4-bit -> 100% PASS (0 Latch, 0 Dangling, 0 Race)
[PASS] Test 2: Dangling Pin Detection -> Bắt chính xác 'btn_in' cô lập & 'btn_pressed_pulse' chưa gán
[PASS] Test 3: Inferred Latch Detection -> Bắt chính xác case thiếu default & if thiếu else
[PASS] Test 4: Race Condition Detection -> Bắt chính xác gán '=' trong khối posedge clk
[PASS] Test 5: Synthesis Resource Profiler -> Đo đạc chính xác LEs, Registers, Pins cho FPGA
================================================================================
>>> TOÀN BỘ 5 TEST CASES CỦA NHÓM 3 ĐÃ VƯỢT QUA 100% (ALL ASSERTIONS PASSED) <<<
================================================================================
```

### test_robustness_battery (rc=0)
```text
+--------------------+--------+------+--------+--------+--------+------------+
| sclk               | input  | 1    | [OK]   | [OK]   | [OK]   | PASS       |
| cs_n               | input  | 1    | [OK]   | [OK]   | [OK]   | PASS       |
| mosi               | input  | 1    | [OK]   | [OK]   | [OK]   | PASS       |
| tx_byte            | input  | [7:0] | [OK]   | [OK]   | [OK]   | PASS       |
| miso               | output | 1    | [OK]   | [OK]   | [OK]   | PASS       |
| rx_byte            | output | [7:0] | [OK]   | [OK]   | [OK]   | PASS       |
| rx_ready           | output | 1    | [OK]   | [OK]   | [OK]   | PASS       |
+-------------------------------------------------------------------------------+
| Trạng thái: TOÀN BỘ 7 CỔNG ĐỀU KHỚP VÀ CHÍNH XÁC 100% (PASS)                  |
+-------------------------------------------------------------------------------+
  -> [DAT]: TC19_SPI_Slave_Interface | Module: 'spi_slave' | Loai: 'CUSTOM_LOGIC' | So cong: 7

[20/20] Dang kiem tra: TC20_CRC8_Generator...
 -> [RTL Port Enforcer]: Da can chinh cac cong Verilog khop 100% voi dac ta!
+-------------------------------------------------------------------------------+
|           KIỂM TRA TÍNH TOÀN VẸN CỔNG TÍN HIỆU (PORT AUDIT)                   |
+-------------------------------------------------------------------------------+
| Tên cổng           | Hướng  | Bit  | RTL    | BSF    | BDF    | Kết quả    |
+--------------------+--------+------+--------+--------+--------+------------+
| clk                | input  | 1    | [OK]   | [OK]   | [OK]   | PASS       |
| rst                | input  | 1    | [OK]   | [OK]   | [OK]   | PASS       |
| data_valid         | input  | 1    | [OK]   | [OK]   | [OK]   | PASS       |
| data_byte          | input  | [7:0] | [OK]   | [OK]   | [OK]   | PASS       |
| crc_out            | output | [7:0] | [OK]   | [OK]   | [OK]   | PASS       |
| crc_valid          | output | 1    | [OK]   | [OK]   | [OK]   | PASS       |
+-------------------------------------------------------------------------------+
| Trạng thái: TOÀN BỘ 6 CỔNG ĐỀU KHỚP VÀ CHÍNH XÁC 100% (PASS)                  |
+-------------------------------------------------------------------------------+
  -> [DAT]: TC20_CRC8_Generator | Module: 'crc_generator' | Loai: 'SHIFT_REG' | So cong: 6

================================================================================
                    TONG KET KET QUA KIEM THU
================================================================================
 Tong so ca kiem thu : 20
 So ca thanh cong    : 20 / 20 (100.0%)
 So ca that bai      : 0

 >>> [TAT CA 20 CA KIEM THU DEU DAT 100% VE TINH DUNG DONG VA CU PHAP] <<<
================================================================================
```

### run_spec2rtl_specs/c.txt (rc=0)
```text
| Tên cổng           | Hướng  | Bit  | RTL    | BSF    | BDF    | Kết quả    |
+--------------------+--------+------+--------+--------+--------+------------+
| bcd                | input  | [3:0] | [OK]   | [OK]   | [OK]   | PASS       |
| seg                | output | [6:0] | [OK]   | [OK]   | [OK]   | PASS       |
+-------------------------------------------------------------------------------+
| Trạng thái: TOÀN BỘ 2 CỔNG ĐỀU KHỚP VÀ CHÍNH XÁC 100% (PASS)                  |
+-------------------------------------------------------------------------------+

[Bước 4.5] Đo đạc mức độ tiêu thụ tài nguyên phần cứng...
+----------------------------------------------------------------------------+
|    THỐNG KÊ TÀI NGUYÊN PHẦN CỨNG VI MẠCH (SYNTHESIS RESOURCE UTILIZATION)  |
+----------------------------------------------------------------------------+
| Tên mạch (Module Entity)   : bcd_to_7seg_anode                             |
| Dòng chip FPGA mục tiêu    : Cyclone II                                    |
| Nguồn dữ liệu đo đạc       : Quartus II Analysis & Synthesis               |
| Tổng phần tử Logic (LEs)   : 7 LEs                                         |
| Tổng Flip-Flop (Registers) : 0 Flip-Flops (Registers)                      |
| Tổng chân I/O sử dụng      : 11 Pins                                       |
| Khả năng tổng hợp mạch     : 100% TỔNG HỢP THÀNH CÔNG (Clean Netlist)      |
+----------------------------------------------------------------------------+
+----------------------------------------------------------------------------+
|           BÁO CÁO PHÂN TÍCH TĨNH PHẦN CỨNG & AST (HARDWARE LINTER)         |
+----------------------------------------------------------------------------+
| Tên thiết kế               : bcd_to_7seg_anode.v                           |
| Trạng thái kiểm tra        : PASS (100% SẠCH LATCH & DANGLING)             |
| Chốt ẩn (Inferred Latches) : 0 lỗi                                         |
| Chân lơ lửng (Dangling)    : 0 chân                                        |
| Vi phạm gán / Race Cond    : 0 điểm                                        |
| Lỗi cấu trúc cú pháp       : 0 lỗi                                         |
+----------------------------------------------------------------------------+

>>> [SPEC2RTL STATUS: THÀNH CÔNG (100% PASS)] <<<
Thời gian thực thi: 1.22 giây
Thư mục dạng sóng mô phỏng: D:\TKLLS\sim

[Các định dạng trực quan sẵn có]:
 1. Sơ đồ BDF   : Mở Quartus II -> D:\TKLLS\quartus\bcd_to_7seg_anode\sch_bcd_to_7seg_anode.bdf
 2. Dạng sóng VWF: Mở Quartus II -> D:\TKLLS\quartus\bcd_to_7seg_anode\Waveform.vwf
 3. RTL Viewer  : Mở Quartus II -> D:\TKLLS\quartus\bcd_to_7seg_anode\BcdTo7segAnode.qpf -> Tools -> Netlist Viewers -> RTL Viewer
 4. Dữ liệu VCD : D:\TKLLS\sim\bcd_to_7seg_anode.vcd
```

### benchmark_week2 (rc=0)
```text
| Khả năng tổng hợp mạch     : 100% TỔNG HỢP THÀNH CÔNG (Clean Netlist)      |
+----------------------------------------------------------------------------+
+----------------------------------------------------------------------------+
|           BÁO CÁO PHÂN TÍCH TĨNH PHẦN CỨNG & AST (HARDWARE LINTER)         |
+----------------------------------------------------------------------------+
| Tên thiết kế               : digital_lock_fsm.v                            |
| Trạng thái kiểm tra        : PASS (100% SẠCH LATCH & DANGLING)             |
| Chốt ẩn (Inferred Latches) : 0 lỗi                                         |
| Chân lơ lửng (Dangling)    : 0 chân                                        |
| Vi phạm gán / Race Cond    : 0 điểm                                        |
| Lỗi cấu trúc cú pháp       : 0 lỗi                                         |
+----------------------------------------------------------------------------+

>>> [SPEC2RTL STATUS: THÀNH CÔNG (100% PASS)] <<<
Thời gian thực thi: 0.44 giây
Thư mục dạng sóng mô phỏng: D:\TKLLS\sim

[Các định dạng trực quan sẵn có]:
 1. Sơ đồ BDF   : Mở Quartus II -> D:\TKLLS\quartus\digital_lock_fsm\sch_digital_lock_fsm.bdf
 2. Dạng sóng VWF: Mở Quartus II -> D:\TKLLS\quartus\digital_lock_fsm\Waveform.vwf
 3. RTL Viewer  : Mở Quartus II -> D:\TKLLS\quartus\digital_lock_fsm\DigitalLockFsm.qpf -> Tools -> Netlist Viewers -> RTL Viewer
 4. Dữ liệu VCD : D:\TKLLS\sim\digital_lock_fsm.vcd

================================================================================
                    BẢNG TỔNG KẾT BENCHMARK TUẦN 2                     
================================================================================
| ID | Mạch (Module)          | Mô phỏng   | AST Linter  | LEs   | FFs  | Pins | Thời gian |
--------------------------------------------------------------------------------
| 1  | uart_tx_8bit           | PASS 100%  | CLEAN [OK]  | 28    | 17   | 13   | 6.77 s |
| 2  | button_debouncer       | PASS 100%  | CLEAN [OK]  | 6     | 6    | 5    | 2.41 s |
| 3  | bcd_to_7seg_anode      | PASS 100%  | CLEAN [OK]  | 7     | 0    | 11   | 2.44 s |
| 4  | canh_bao_an_ninh_bao_chay_nha_thong_minh | PASS 100%  | CLEAN [OK]  | 4     | 4    | 9    | 2.41 s |
| 5  | decoder_3to8           | PASS 100%  | CLEAN [OK]  | 8     | 0    | 12   | 2.48 s |
| 6  | digital_lock_fsm       | PASS 100%  | CLEAN [OK]  | 25    | 9    | 14   | 2.48 s |
================================================================================
>> TỶ LỆ PASS@1 MÔ PHỎNG MODELSIM: 6/6 (100.0%)
>> TỶ LỆ SẠCH CHỐT ẨN & CHÂN LƠ LỬNG: 6/6 (100.0%)
>> TỔNG THỜI GIAN THỰC THI: 18.98 giây

[+] Đã xuất báo cáo chi tiết Tuần 2 vào: D:\TKLLS\reports\REPORT_TUAN_2_BENCHMARK.md
```

### benchmark_70_rag (rc=0)
```text
| keyword        | 8/28 (28.6%)       | 14/28 (50.0%)      | 0.3869     | 246.72     |
| bm25           | 13/28 (46.4%)      | 18/28 (64.3%)      | 0.5357     | 235.38     |
| hybrid         | 8/28 (28.6%)       | 20/28 (71.4%)      | 0.4762     | 305.63     |
| vector         | 8/28 (28.6%)       | 10/28 (35.7%)      | 0.3155     | 3.96       |

--- PHAN TICH THEO NGON NGU (14 VI / 14 EN) ---
  Tieng Viet (14): keyword: R@1=8/14 R@3=11/14 MRR=0.667 | bm25: R@1=11/14 R@3=12/14 MRR=0.810 | hybrid: R@1=7/14 R@3=12/14 MRR=0.667 | vector: R@1=4/14 R@3=6/14 MRR=0.345
  Tieng Anh  (14): keyword: R@1=0/14 R@3=3/14 MRR=0.107 | bm25: R@1=2/14 R@3=6/14 MRR=0.262 | hybrid: R@1=1/14 R@3=8/14 MRR=0.286 | vector: R@1=4/14 R@3=4/14 MRR=0.286

--- CHI TIET TUNG TRUY VAN (RANK: 1..3, 0 = MISS) ---
| ID   | Lang | Family                   | kw  | bm25 | hyb | vec | Hybrid Top-1                 |
--------------------------------------------------------------------------------------------
| Q01  | vi   | UART TX                  | 0   | 1    | 1   | 3   | uart_tx_8bit                 |
| Q02  | en   | UART RX                  | 0   | 3    | 0   | 0   | receiver                     |
| Q03  | vi   | SPI Master               | 1   | 1    | 1   | 0   | spi_master_basic             |
| Q04  | en   | SPI Slave                | 0   | 0    | 3   | 0   | altera_avalon_pio_4lxvnb4y   |
| Q05  | en   | I2C Bus                  | 0   | 0    | 0   | 0   | I2C_WRITE_WDATA              |
| Q06  | vi   | Synchronous FIFO         | 1   | 1    | 1   | 1   | fifo_syn_8x8                 |
| Q07  | en   | Asynchronous FIFO        | 0   | 0    | 0   | 0   | sync_fifo_count              |
| Q08  | vi   | Gray Counter             | 3   | 1    | 2   | 0   | dual_flop_sync               |
| Q09  | vi   | BCD Counter              | 0   | 3    | 1   | 1   | bcd_counter_59               |
| Q10  | en   | Up-Down Counter          | 2   | 2    | 3   | 0   | updown                       |
| Q11  | vi   | Traffic Light FSM        | 1   | 1    | 3   | 0   | microwave_timer_controller   |
| Q12  | vi   | Vending Machine FSM      | 1   | 1    | 2   | 0   | may_ban_nuoc                 |
| Q13  | en   | Digital Lock FSM         | 0   | 1    | 2   | 0   | controller                   |
| Q14  | en   | ALU                      | 2   | 1    | 2   | 1   | firebird_alu                 |
| Q15  | vi   | Multiplier               | 2   | 0    | 2   | 2   | multiplier_4x4               |
| Q16  | en   | Divider                  | 0   | 2    | 3   | 1   | DIV                          |
| Q17  | vi   | PWM Generator            | 2   | 1    | 1   | 1   | pwm_generator_8bit           |
| Q18  | vi   | Decoder 3-to-8           | 0   | 0    | 0   | 0   | decoder_4to16                |
| Q19  | en   | BCD to 7-Segment         | 0   | 0    | 0   | 0   | BCD                          |
| Q20  | en   | Priority Encoder         | 0   | 0    | 2   | 0   | priority_encoder_8_3         |
| Q21  | vi   | Universal Shift Register | 1   | 1    | 1   | 0   | shift_reg_universal          |
| Q22  | en   | SIPO Shift Register      | 2   | 3    | 1   | 1   | serial2parallel              |
| Q23  | vi   | Button Debouncer         | 1   | 1    | 2   | 1   | debouncer_sync               |
| Q24  | en   | Watchdog Timer           | 0   | 0    | 0   | 0   | button_pulse                 |
| Q25  | vi   | Frequency Divider        | 1   | 1    | 0   | 0   | pwm_fixed_1khz               |
| Q26  | en   | Edge / Pulse Detector    | 0   | 0    | 2   | 1   | edgedetect                   |
| Q27  | vi   | CDC Synchronizer         | 1   | 1    | 1   | 0   | dual_flop_sync               |
| Q28  | en   | CRC-8 Generator          | 0   | 0    | 0   | 0   | div_16bit                    |
```

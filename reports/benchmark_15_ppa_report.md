# Benchmark 15 Mạch Chuẩn (Cấp 1 → Cấp 3) — Oracle & Quartus II Cyclone II PPA

- **Thiết bị FPGA:** Altera Cyclone II `EP2C35F672C6`
- **Tỷ lệ PASS mô phỏng (`iverilog` + `!==`):** **15/15 (100.0%)**
- **Tỷ lệ trích xuất Sơ đồ FSM (Mermaid):** **5/5**

| # | Cấp độ | Module | Sim | FSM | LE | FF | Pins | Fmax (MHz) | Slack (ns) | Nguồn PPA | Giây |
| :---: | :--- | :--- | :---: | :---: | ---: | ---: | ---: | ---: | ---: | :--- | ---: |
| 1 | Tier1-Comb | `bcd_to_excess3` | passed | OK | 4 | 0 | 8 | — | — | quartus_ii_13.0sp1 | 18.29 |
| 2 | Tier1-Comb | `popcount_8bit` | passed | OK | 12 | 0 | 12 | — | — | quartus_ii_13.0sp1 | 14.66 |
| 3 | Tier1-Seq | `dem_len_xuong_4bit` | passed | OK | 6 | 4 | 8 | 600.24 | +18.334 | quartus_ii_13.0sp1 | 15.13 |
| 4 | Tier1-Seq | `gray_counter_4bit` | passed | OK | 9 | 7 | 7 | 552.79 | +18.191 | quartus_ii_13.0sp1 | 26.79 |
| 5 | Tier1-Seq | `pulse_detector` | passed | OK | 2 | 2 | 4 | 944.29 | +18.941 | quartus_ii_13.0sp1 | 22.09 |
| 6 | Tier2-Arith | `alu_4bit` | passed | OK | 34 | 4 | 18 | — | +9.000 | quartus_ii_13.0sp1 | 14.66 |
| 7 | Tier2-FSM | `sequence_detector_1011` | passed | OK | 4 | 4 | 4 | 938.09 | +18.934 | quartus_ii_13.0sp1 | 22.42 |
| 8 | Tier2-FSM | `vending_machine` | passed | OK | 9 | 5 | 6 | 576.04 | +18.264 | quartus_ii_13.0sp1 | 22.89 |
| 9 | Tier2-FSM | `traffic_light` | passed | OK | 9 | 5 | 5 | 554.02 | +18.195 | quartus_ii_13.0sp1 | 20.43 |
| 10 | Tier2-FSM | `khoa_cua_4bit` | passed | OK | 15 | 6 | 8 | 407.17 | +17.544 | quartus_ii_13.0sp1 | 21.24 |
| 11 | Tier3-Periph | `pwm_4bit` | passed | OK | 8 | 5 | 7 | 400.64 | +17.504 | quartus_ii_13.0sp1 | 17.50 |
| 12 | Tier3-Datapath | `shift_reg_universal` | passed | OK | 5 | 4 | 14 | 793.65 | +18.740 | quartus_ii_13.0sp1 | 21.22 |
| 13 | Tier3-Memory | `single_port_ram` | passed | OK | 184 | 136 | 23 | 169.64 | +14.105 | quartus_ii_13.0sp1 | 22.06 |
| 14 | Tier3-Memory | `fifo_syn` | passed | OK | 99 | 82 | 22 | 228.05 | +15.615 | quartus_ii_13.0sp1 | 22.40 |
| 15 | Tier3-Protocol | `uart_tx_8n1` | passed | OK | 27 | 16 | 13 | 294.55 | +16.605 | quartus_ii_13.0sp1 | 5.52 |

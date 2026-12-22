# Bảng 2 — Ablation 4 cấu hình (tự sinh từ benchmarks/run_ablation.py)

- Backend: `pregenerated` | Số task: 10 | Decontaminate: True | Self-TB: False | Reflection retries: 3

| Cấu hình | Gen OK | Extraction hợp lệ | Lint sạch | Có TB chấm | Pass@1 | Final Pass | Nguồn TB |
|---|---:|---:|---:|---:|---:|---:|---|
| A_base | 10/10 (100.0%) | 9/10 (90.0%) | 9/9 (100.0%) | 9 | 1/9 (11.1%) | 1/9 (11.1%) | golden_tb_dir |
| B_distilled | 10/10 (100.0%) | 1/10 (10.0%) | 1/1 (100.0%) | 1 | 1/1 (100.0%) | 1/1 (100.0%) | golden_tb_dir |
| C_distilled_rag | 10/10 (100.0%) | 1/10 (10.0%) | 1/1 (100.0%) | 1 | 1/1 (100.0%) | 1/1 (100.0%) | golden_tb_dir |
| D_full | 10/10 (100.0%) | 1/10 (10.0%) | 1/1 (100.0%) | 1 | 1/1 (100.0%) | 1/1 (100.0%) | golden_tb_dir |

> Pass@1/Final Pass tính trên tập task có testbench chấm được (cột 'Có TB chấm'); extraction/lint tính trên toàn bộ task.

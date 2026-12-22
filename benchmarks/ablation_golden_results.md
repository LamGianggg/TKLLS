# Bảng 2 — Ablation 4 cấu hình (tự sinh từ benchmarks/run_ablation.py)

- Backend: `pregenerated` | Số task: 30 | Decontaminate: True | Self-TB: False | Reflection retries: 3

| Cấu hình | Gen OK | Extraction hợp lệ | Lint sạch | Có TB chấm | Pass@1 | Final Pass | Nguồn TB |
|---|---:|---:|---:|---:|---:|---:|---|
| D_full | 30/30 (100.0%) | 30/30 (100.0%) | 25/30 (83.3%) | 30 | 19/30 (63.3%) | 21/30 (70.0%) | golden_tb_dir |

> Pass@1/Final Pass tính trên tập task có testbench chấm được (cột 'Có TB chấm'); extraction/lint tính trên toàn bộ task.

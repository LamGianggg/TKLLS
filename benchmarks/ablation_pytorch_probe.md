# Bảng 2 — Ablation 4 cấu hình (tự sinh từ benchmarks/run_ablation.py)

- Backend: `pytorch` | Số task: 1 | Decontaminate: False | Self-TB: False | Reflection retries: 3

| Cấu hình | Gen OK | Extraction hợp lệ | Lint sạch | Có TB chấm | Pass@1 | Final Pass | Nguồn TB |
|---|---:|---:|---:|---:|---:|---:|---|
| B_distilled | 0/1 (0.0%) | 0/1 (0.0%) | 0/0 (n/a) | 0 | 0/0 (n/a) | 0/0 (n/a) | none |

> Pass@1/Final Pass tính trên tập task có testbench chấm được (cột 'Có TB chấm'); extraction/lint tính trên toàn bộ task.

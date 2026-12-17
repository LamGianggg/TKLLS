"""
Module: benchmarks/fetch_golden_tb.py
Mô tả: Gom golden testbench upstream cho 30 task trong benchmarks/ablation_eval.json
        vào thư mục data/golden_tb/ (đặt tên file theo task id, đúng định dạng mà
        benchmarks/run_ablation.py --golden-tb-dir tìm).

Nguồn upstream:
  - VerilogEval (NVlabs/verilog-eval, dataset_spec-to-rtl):
    mỗi Prob có <Prob>_ref.sv (module RefModule) và <Prob>_test.sv (testbench
    kiểm chứng DUT có tên TopModule so với RefModule). File xuất ra ghép
    ref + test để mô phỏng chỉ cần [ứng viên, file này]; iverilog/ModelSim
    (-sv/-g2012) biên dịch cả hai.
  - RTLLM (hkust-zhiyao/RTLLM): mỗi design có thư mục riêng chứa testbench.v.
    Ánh xạ theo tên module; ngoại lệ dual_port_RAM -> thư mục asyn_fifo.

Cách dùng:
  git clone --depth 1 https://github.com/NVlabs/verilog-eval <thu-muc-ve>
  git clone --depth 1 https://github.com/hkust-zhiyao/RTLLM <thu-muc-rtllm>
  python benchmarks/fetch_golden_tb.py --verilog-eval-dir <thu-muc-ve> \
      --rtllm-dir <thu-muc-rtllm>

Kết quả: data/golden_tb/<task_id>.v cho từng task tìm được + MANIFEST.json
ghi nguồn upstream và commit hash (nếu có .git) để trích dẫn trong bài báo.
"""

import argparse
import json
import os
import subprocess
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_BENCHMARK = os.path.join(ROOT, "benchmarks", "ablation_eval.json")
DEFAULT_OUT = os.path.join(ROOT, "data", "golden_tb")

# module_name trong ablation_eval -> tên thư mục design upstream RTLLM
RTLLM_DIR_ALIASES = {"dual_port_ram": "asyn_fifo"}


def git_commit(repo_dir):
    try:
        out = subprocess.run(
            ["git", "-C", repo_dir, "rev-parse", "HEAD"],
            capture_output=True, text=True, timeout=15)
        return out.stdout.strip() or None
    except Exception:
        return None


def find_rtllm_testbench(rtllm_dir, module_name):
    """Tìm testbench.v trong thư mục upstream trùng tên module (không phân biệt hoa thường)."""
    wanted = RTLLM_DIR_ALIASES.get(module_name.lower(), module_name.lower())
    for dirpath, dirnames, filenames in os.walk(rtllm_dir):
        if os.path.basename(dirpath).lower() == wanted and "testbench.v" in filenames:
            return os.path.join(dirpath, "testbench.v")
    return None


def main():
    parser = argparse.ArgumentParser(description="Gom golden TB upstream vào data/golden_tb/")
    parser.add_argument("--benchmark", default=DEFAULT_BENCHMARK)
    parser.add_argument("--verilog-eval-dir", required=True, help="Bản clone NVlabs/verilog-eval")
    parser.add_argument("--rtllm-dir", required=True, help="Bản clone hkust-zhiyao/RTLLM")
    parser.add_argument("--out-dir", default=DEFAULT_OUT)
    args = parser.parse_args()

    with open(args.benchmark, encoding="utf-8") as f:
        tasks = json.load(f)

    ve_dir = os.path.join(args.verilog_eval_dir, "dataset_spec-to-rtl")
    os.makedirs(args.out_dir, exist_ok=True)
    manifest = {
        "verilog_eval_commit": git_commit(args.verilog_eval_dir),
        "rtllm_commit": git_commit(args.rtllm_dir),
        "verilog_eval_remote": "https://github.com/NVlabs/verilog-eval",
        "rtllm_remote": "https://github.com/hkust-zhiyao/RTLLM",
        "tasks": {},
    }

    found, missing = 0, []
    for task in tasks:
        task_id = task["id"]
        module = task.get("module_name") or task.get("name") or ""
        dest = os.path.join(args.out_dir, f"{task_id}.v")
        entry = {"source": task.get("source"), "module_name": module}

        if (task.get("source") or "").lower().startswith("nvidia"):
            # ve_Prob001_zero -> Prob001_zero trong dataset_spec-to-rtl/
            prob = task_id[3:] if task_id.startswith("ve_") else task_id
            ref_path = os.path.join(ve_dir, f"{prob}_ref.sv")
            test_path = os.path.join(ve_dir, f"{prob}_test.sv")
            if os.path.exists(ref_path) and os.path.exists(test_path):
                with open(ref_path, encoding="utf-8", errors="replace") as f:
                    ref_code = f.read()
                with open(test_path, encoding="utf-8", errors="replace") as f:
                    test_code = f.read()
                with open(dest, "w", encoding="utf-8") as f:
                    f.write("// Golden reference (upstream *_ref.sv) + golden testbench (*_test.sv)\n")
                    f.write(ref_code.rstrip() + "\n\n" + test_code)
                entry.update(status="found", upstream=f"{prob}_ref.sv + {prob}_test.sv")
                found += 1
            else:
                entry["status"] = "missing"
                missing.append(task_id)
        else:  # RTLLM
            tb_path = find_rtllm_testbench(args.rtllm_dir, module)
            if tb_path:
                with open(tb_path, encoding="utf-8", errors="replace") as f:
                    tb_code = f.read()
                with open(dest, "w", encoding="utf-8") as f:
                    f.write(tb_code)
                # Một số TB RTLLM đọc file dữ liệu bằng $readmemh (vd tri_gen.txt,
                # reference.dat) nằm cùng thư mục upstream -> sao chép vào
                # <task_id>_assets/ để run_ablation đặt cạnh TB khi mô phỏng.
                asset_dir = os.path.join(args.out_dir, f"{task_id}_assets")
                src_dir = os.path.dirname(tb_path)
                copied = []
                for fname in os.listdir(src_dir):
                    if fname.lower() in ("testbench.v", "makefile", "design_description.txt") \
                            or fname.lower().startswith("verified_"):
                        continue
                    src_file = os.path.join(src_dir, fname)
                    if os.path.isfile(src_file):
                        os.makedirs(asset_dir, exist_ok=True)
                        with open(src_file, "rb") as fsrc, \
                                open(os.path.join(asset_dir, fname), "wb") as fdst:
                            fdst.write(fsrc.read())
                        copied.append(fname)
                if copied:
                    entry["assets"] = copied
                entry.update(status="found",
                             upstream=os.path.relpath(tb_path, args.rtllm_dir))
                found += 1
            else:
                entry["status"] = "missing"
                missing.append(task_id)
        manifest["tasks"][task_id] = entry
        print(f"  [{task_id}] {entry['status']} ({entry.get('upstream', '')})")

    with open(os.path.join(args.out_dir, "MANIFEST.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    print(f"\n[*] Tìm thấy golden TB cho {found}/{len(tasks)} task; thiếu: {missing or 'không có'}")
    print(f"[*] Đã ghi manifest: {os.path.join(args.out_dir, 'MANIFEST.json')}")


if __name__ == "__main__":
    main()

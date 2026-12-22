import subprocess, sys, time, pathlib, datetime, os
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")
os.environ["PYTHONIOENCODING"]="utf-8"
ROOT = pathlib.Path(r"D:\TKLLS")
PY = sys.executable
steps = [
 ("eda_finder", [PY, "agent/eda_finder.py"]),
 ("test_group3_linter", [PY, "agent/test_group3_linter.py"]),
 ("test_robustness_battery", [PY, "agent/test_robustness_battery.py"]),
 ("counter_4bit_compile_sim_check", None),  # placeholder handled below via run_spec2rtl
 ("run_spec2rtl_specs/c.txt", [PY, "agent/run_spec2rtl.py", "specs/c.txt"]),
 ("benchmark_week2", [PY, "benchmarks/benchmark_week2_spec2rtl.py"]),
 ("benchmark_70_rag", [PY, "benchmarks/benchmark_70_rag.py"]),
]
results=[]
logdir = ROOT/"reports"/"run_on_D_logs"; logdir.mkdir(parents=True, exist_ok=True)
for name, cmd in steps:
    if cmd is None: continue
    print(f"\n=== {name}: {' '.join(cmd)}", flush=True)
    t0=time.time()
    try:
        p=subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=1200, encoding="utf-8", errors="replace")
        out=(p.stdout or "")+(p.stderr or ""); rc=p.returncode
    except subprocess.TimeoutExpired as e:
        out=((e.stdout or b"").decode("utf-8","replace") if isinstance(e.stdout,bytes) else (e.stdout or ""))+"\nTIMEOUT"; rc="TIMEOUT"
    dt=time.time()-t0
    (logdir/f"{name.replace('/','_').replace(chr(92),'_')}.log").write_text(out, encoding="utf-8")
    tail="\n".join(out.strip().splitlines()[-25:])
    print(tail); print(f"--- rc={rc} dt={dt:.1f}s")
    results.append((name, rc, round(dt,1)))
report=ROOT/"reports"/"REPORT_RUN_ON_D_2026-12-22.md"
lines=[ "# Báo cáo chạy toàn trình trên ổ D — Spec2RTL (D:\\TKLLS)", "",
 f"- Thời gian: {datetime.datetime.now().isoformat(timespec='seconds')}",
 f"- Python: {PY}", "- Máy: Windows, GPU RTX 3050 8GB (nvidia-smi), Quartus/ModelSim tại D:\\luan_ly_so", "",
 "| Bước | Exit | Thời gian (s) | Log |", "|---|---|---|---|"]
for n,rc,dt in results:
    lines.append(f"| {n} | {rc} | {dt} | reports/run_on_D_logs/{n.replace('/','_')}.log |")
lines += ["", "## Chi tiết đuôi log", ""]
for n,rc,dt in results:
    txt=(logdir/f"{n.replace('/','_').replace(chr(92),'_')}.log").read_text(encoding="utf-8",errors="replace")
    lines += [f"### {n} (rc={rc})", "```text", "\n".join(txt.strip().splitlines()[-40:]), "```", ""]
report.write_text("\n".join(lines), encoding="utf-8")
print("\nREPORT:", report)
print(results)

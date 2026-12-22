import json, os, sys, shutil, subprocess, re
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT=r"D:\TKLLS"; sys.path.insert(0, os.path.join(ROOT,"agent"))
res=json.load(open(os.path.join(ROOT,"benchmarks/ablation_golden_results.json"),encoding="utf-8"))
passed=[r for r in res["records"] if r.get("final_pass")]
QUARTUS=r"D:\luan_ly_so\quartus\bin64\quartus_map.exe"
from synthesis_profiler import SynthesisProfiler
out=[]
for r in passed:
    tid=r["task_id"]; mod=r["module"]
    src=os.path.join(ROOT,"benchmarks/pregen_golden/D_full",tid+".v")
    work=os.path.join(ROOT,"benchmarks/golden_synth_work",tid)
    os.makedirs(work, exist_ok=True)
    shutil.copy(src, os.path.join(work, tid+".v"))
    proj="synth_"+re.sub(r'[^A-Za-z0-9_]','_',tid)
    open(os.path.join(work,proj+".qpf"),"w").write(f'PROJECT_REVISION = "{proj}"\n')
    qsf="\n".join([
      'set_global_assignment -name FAMILY "Cyclone II"',
      'set_global_assignment -name DEVICE EP2C35F672C6',
      f'set_global_assignment -name TOP_LEVEL_ENTITY "{mod}"',
      f'set_global_assignment -name VERILOG_FILE "{tid}.v"',
      'set_global_assignment -name SEARCH_PATH "."',""])
    open(os.path.join(work,proj+".qsf"),"w").write(qsf)
    p=subprocess.run([QUARTUS, proj], cwd=work, capture_output=True, text=True, timeout=600, encoding="utf-8", errors="replace")
    st=SynthesisProfiler.parse_quartus_map_summary(work, proj)
    print(tid, "module=",mod, "rc=",p.returncode, st)
    out.append({"task_id":tid,"module":mod,"quartus_rc":p.returncode,"synth":st})
json.dump(out, open(os.path.join(ROOT,"benchmarks/golden_synth_results.json"),"w",encoding="utf-8"), ensure_ascii=False, indent=2, default=str)
ok=[o for o in out if o["synth"].get("logic_elements") is not None]
print(f"Quartus measured: {len(ok)}/{len(out)}; total LEs={sum(o['synth'].get('logic_elements') or 0 for o in ok)} FFs={sum(o['synth'].get('total_registers') or 0 for o in ok)}")

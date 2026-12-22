import json, os, sys, shutil
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT=r"D:\TKLLS"; sys.path.insert(0, os.path.join(ROOT,"agent")); sys.path.insert(0, ROOT)
res=json.load(open(os.path.join(ROOT,"benchmarks/ablation_golden_results.json"),encoding="utf-8"))
recs=res if isinstance(res,list) else res.get("records",res.get("results",[]))
print("records:", len(recs))
if recs: print("keys:", list(recs[0].keys()))
passed=[r for r in recs if r.get("final_pass")]
print("passed:", [(r.get("task_id"), r.get("pass_at_1"), r.get("final_pass")) for r in passed])
from synthesis_profiler import SynthesisProfiler
out=[]
for r in passed:
    tid=r.get("task_id")
    src=os.path.join(ROOT,"benchmarks/pregen_golden/D_full",tid+".v")
    work=os.path.join(ROOT,"benchmarks/golden_synth_work",tid)
    os.makedirs(work, exist_ok=True)
    shutil.copy(src, os.path.join(work, os.path.basename(src)))
    try:
        st=SynthesisProfiler.profile_module(work, tid.replace("-","_"), src)
    except Exception as e:
        st={"error":str(e)}
    print(tid, st); out.append({"id":tid,"synth":st})
json.dump(out, open(os.path.join(ROOT,"benchmarks/golden_synth_results.json"),"w",encoding="utf-8"), ensure_ascii=False, indent=2, default=str)
print("wrote benchmarks/golden_synth_results.json")

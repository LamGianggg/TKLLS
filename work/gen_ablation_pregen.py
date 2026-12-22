import sys, os, json, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT=r"D:\TKLLS"
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT,"agent")); sys.path.insert(0, os.path.join(ROOT,"benchmarks"))
from llama_cpp import Llama
import run_ablation as RA

IDS=["rtllm1_adder_8bit","rtllm1_adder_16bit","rtllm1_signal_generator","rtllm2_JC_counter","rtllm2_alu",
     "ve_Prob001_zero","ve_Prob005_notgate","ve_Prob009_popcount3","ve_Prob013_m2014_q4e","ve_Prob017_mux2to1v"]
tasks_all=json.load(open(os.path.join(ROOT,"benchmarks/ablation_eval.json"),encoding="utf-8"))
tasks=[t for t in tasks_all if t["id"] in IDS]
assert len(tasks)==len(IDS), tasks
json.dump(tasks, open(os.path.join(ROOT,"benchmarks/ablation_eval_subset10.json"),"w",encoding="utf-8"), ensure_ascii=False, indent=2)
print("subset tasks:", [t["id"] for t in tasks], flush=True)

# Decontaminated KB (same function as run_ablation scoring)
db_path, teacher_path, removed = RA.build_filtered_kb(tasks, os.path.join(ROOT,"benchmarks/ablation_work_real/_decontaminated_kb"))
print("decontaminated removed:", removed, flush=True)
from knowledge_matcher import KnowledgeMatcher
matcher=KnowledgeMatcher(db_path=db_path, teacher_path=teacher_path, vector_backend="lsa")
rag_ctx={}
for t in tasks:
    try: rag_ctx[t["id"]]=matcher.format_rag_context(t["spec"], top_k=2) or ""
    except Exception as e: rag_ctx[t["id"]]=""; print("rag fail", t["id"], e)
    print(t["id"], "rag chars:", len(rag_ctx[t["id"]]), flush=True)

BASE=os.path.join(ROOT,"models/Qwen2.5-Coder-3B-Instruct.Q4_K_M.gguf")
ADAPTER=os.path.join(ROOT,"models/qwen2.5_3b_verilog_dpo.gguf")
OUT=os.path.join(ROOT,"benchmarks/pregen_ablation_real")
CONFIGS={"A_base":(False,False),"B_distilled":(True,False),"C_distilled_rag":(True,True),"D_full":(True,True)}
raw_log={}
if len(sys.argv)>1: CONFIGS={k:v for k,v in CONFIGS.items() if k in sys.argv[1:]}
for cfg,(distilled,use_rag) in CONFIGS.items():
    os.makedirs(os.path.join(OUT,cfg), exist_ok=True)
    todo=[t for t in tasks if not os.path.exists(os.path.join(OUT,cfg,t["id"]+".v"))]
    if not todo:
        print(cfg,"all done"); continue
    print(f"\n=== {cfg} distilled={distilled} rag={use_rag} todo={len(todo)} ===", flush=True)
    ll=Llama(model_path=BASE, n_ctx=4096, n_gpu_layers=0, verbose=False, lora_path=ADAPTER if distilled else None)
    for t in todo:
        user=t["spec"] + (f"\n\n### Thiết kế tham khảo từ kho tri thức (RAG):\n{rag_ctx[t['id']].strip()}" if use_rag and rag_ctx[t["id"]].strip() else "")
        t0=time.time()
        try:
            out=ll.create_chat_completion(messages=[{"role":"system","content":RA.SYSTEM_PROMPT},{"role":"user","content":user}], max_tokens=1024, temperature=0.2, top_p=0.9)
            txt=out["choices"][0]["message"]["content"] or ""
        except Exception as e:
            txt=""; print("GEN FAIL",t["id"],e,flush=True)
        open(os.path.join(OUT,cfg,t["id"]+".v"),"w",encoding="utf-8").write(txt)
        raw_log[f"{cfg}/{t['id']}"]={"chars":len(txt),"extract_ok": RA.extract_verilog(txt) is not None, "secs":round(time.time()-t0,1)}
        print(f"[{cfg}] {t['id']} chars={len(txt)} extract={raw_log[f'{cfg}/{t['id']}']['extract_ok']} {round(time.time()-t0,1)}s", flush=True)
    del ll
json.dump(raw_log, open(os.path.join(ROOT,"benchmarks/pregen_ablation_real/raw_log.json"),"w",encoding="utf-8"), ensure_ascii=False, indent=2)
print("DONE pregen ->", OUT)

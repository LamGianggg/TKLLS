import sys, json, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from llama_cpp import Llama
tasks=json.load(open(r"D:\TKLLS\benchmarks\ablation_eval_subset10.json",encoding="utf-8"))
t=[x for x in tasks if x["id"]=="ve_Prob005_notgate"][0]
ll=Llama(model_path=r"D:\TKLLS\models\Qwen2.5-Coder-3B-Instruct.Q4_K_M.gguf", n_ctx=8192, n_gpu_layers=0, verbose=False, lora_path=r"D:\TKLLS\models\qwen2.5_3b_verilog_dpo.gguf")
t0=time.time()
out=ll.create_chat_completion(messages=[{"role":"system","content":"Bạn là chuyên gia thiết kế vi mạch kỹ thuật số (Hardware Digital IC Architect). Hãy chuyển đổi đặc tả yêu cầu thành mã Verilog synthesizable chuẩn IEEE 1364-2001. Tuyệt đối không để chốt ẩn (inferred latches), không để chân lơ lửng (dangling pins) và luôn sử dụng phép gán non-blocking (<=) cho logic tuần tự."},{"role":"user","content":t["spec"]}], max_tokens=2048, temperature=0.2, top_p=0.9)
txt=out["choices"][0]["message"]["content"] or ""
open(r"D:\TKLLS\work\b_long_sample.txt","w",encoding="utf-8").write(txt)
print("chars",len(txt),"module", "module" in txt, "endmodule", "endmodule" in txt, "secs", round(time.time()-t0,1))
print("TAIL:", txt[-300:])

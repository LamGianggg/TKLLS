import sys, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from llama_cpp import Llama
BASE=r"D:\TKLLS\models\Qwen2.5-Coder-3B-Instruct.Q4_K_M.gguf"
ADAPTER=r"D:\TKLLS\models\qwen2.5_3b_verilog_dpo.gguf"
prompt="Thiết kế bộ đếm lên 4-bit (counter_4bit) với cổng clk, rst (active high), en, output [3:0] count. Chỉ trả về mã Verilog module...endmodule."
def gen(ll,label):
    t0=time.time()
    out=ll.create_chat_completion(messages=[{"role":"system","content":"Bạn là chuyên gia thiết kế vi mạch. Trả lời bằng mã Verilog IEEE 1364-2001, không chốt ẩn, non-blocking cho logic tuần tự."},{"role":"user","content":prompt}], max_tokens=300, temperature=0.2)
    txt=out["choices"][0]["message"]["content"]
    print(f"\n===== {label} ({round(time.time()-t0,1)}s) =====\n", txt[:1000]); return txt
ll=Llama(model_path=BASE, n_ctx=2048, n_gpu_layers=0, verbose=False)
print("LoRA supported:", ll._lora_adapter)
a=gen(ll,"BASE")
ll2=Llama(model_path=BASE, n_ctx=2048, n_gpu_layers=0, verbose=False, lora_path=ADAPTER)
print("adapter loaded:", ll2._lora_adapter)
b=gen(ll2,"BASE+LoRA distilled")
print("\nDIFFERENT:", a.strip()!=b.strip())

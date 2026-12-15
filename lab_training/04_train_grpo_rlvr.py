#!/usr/bin/env python3
"""04_train_grpo_rlvr.py — Kich ban 5: Online GRPO / RLVR voi phan thuong xac thuc tu iverilog + VerilogLinter.

Chay tren 48GB VRAM (RTX 6000 Ada, GPU 2) bang QLoRA NF4 + TRL GRPOTrainer.
Ham thuong xac thuc [0.0, 1.0]:
  - 0.15: Dinh dang sach (khong markdown fence, khong loi giai thich thua)
  - 0.15: Khop chinh xac ten module
  - 0.35: Bien dich sach qua `iverilog -g2005`
  - 0.15: Vuot qua `VerilogLinter` (khong tu khoa SystemVerilog, khong loi tinh)
  - 0.20: Ty le khop danh sach cong voi RTL tham chieu
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

os.environ.setdefault("CUDA_VISIBLE_DEVICES", "2")
os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from eda_verifier import verify_candidate

SYSTEM_RTL = (
    "Write synthesizable IEEE 1364-2001 Verilog for Quartus II. Preserve the exact "
    "module name, port widths, reset type, and cycle behavior. Return only a single RTL module."
)


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", type=str, default="Qwen/Qwen2.5-Coder-14B-Instruct")
    ap.add_argument("--adapter", type=str, default="", help="Khoi dong tu adapter SFT/Curriculum")
    ap.add_argument("--prompts", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--rank", type=int, default=32)
    ap.add_argument("--num-generations", type=int, default=4)
    ap.add_argument("--max-steps", type=int, default=200)
    ap.add_argument("--max-completion-len", type=int, default=768)
    ap.add_argument("--lr", type=float, default=1.5e-5)
    ap.add_argument("--beta", type=float, default=0.04)
    return ap.parse_args()


def main() -> None:
    args = parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    import torch
    from datasets import Dataset
    from peft import LoraConfig, PeftModel, get_peft_model, prepare_model_for_kbit_training
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
    from trl import GRPOConfig, GRPOTrainer

    tokenizer = AutoTokenizer.from_pretrained(args.model, trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "left"

    raw_rows = [json.loads(x) for x in args.prompts.read_text(encoding="utf-8").splitlines() if x.strip()]
    records = []
    for r in raw_rows:
        msgs = [
            {"role": "system", "content": SYSTEM_RTL},
            {"role": "user", "content": r["prompt"]},
        ]
        chat_prompt = tokenizer.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
        records.append({
            "prompt": chat_prompt,
            "expected_top": r.get("top", ""),
            "reference_rtl": r.get("reference_rtl", ""),
        })
    ds = Dataset.from_list(records)

    bnb = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.bfloat16,
        bnb_4bit_use_double_quant=True,
    )
    model = AutoModelForCausalLM.from_pretrained(
        args.model,
        quantization_config=bnb,
        device_map="auto",
        trust_remote_code=True,
    )
    model.config.use_cache = False
    model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)

    if args.adapter and Path(args.adapter).exists():
        print(f"Warm-starting GRPO from adapter: {args.adapter}")
        model = PeftModel.from_pretrained(model, str(args.adapter), is_trainable=True)
    else:
        lora_cfg = LoraConfig(
            r=args.rank,
            lora_alpha=args.rank * 2,
            lora_dropout=0.05,
            bias="none",
            task_type="CAUSAL_LM",
            target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
        )
        model = get_peft_model(model, lora_cfg)

    def eda_reward_fn(completions, expected_top=None, reference_rtl=None, **kwargs):
        rewards = []
        tops = expected_top or [""] * len(completions)
        refs = reference_rtl or [""] * len(completions)
        for comp, top, ref in zip(completions, tops, refs):
            text = comp[0]["content"] if isinstance(comp, list) else str(comp)
            res = verify_candidate(text, expected_top=top, reference_rtl=ref)
            rewards.append(float(res["reward"]))
        return rewards

    grpo_cfg = GRPOConfig(
        output_dir=str(args.out / "checkpoints"),
        max_steps=args.max_steps,
        per_device_train_batch_size=args.num_generations,
        gradient_accumulation_steps=2,
        num_generations=args.num_generations,
        max_completion_length=args.max_completion_len,
        learning_rate=args.lr,
        beta=args.beta,
        bf16=True,
        optim="paged_adamw_8bit",
        logging_steps=5,
        save_steps=50,
        save_total_limit=2,
        report_to="none",
    )

    trainer = GRPOTrainer(
        model=model,
        args=grpo_cfg,
        train_dataset=ds,
        reward_funcs=[eda_reward_fn],
        processing_class=tokenizer,
    )
    res = trainer.train()

    adapter_dir = args.out / "adapter"
    trainer.model.save_pretrained(str(adapter_dir))
    tokenizer.save_pretrained(str(adapter_dir))
    (args.out / "grpo_metrics.json").write_text(
        json.dumps({"train_loss": float(res.training_loss), "max_steps": args.max_steps}, indent=2),
        encoding="utf-8",
    )
    print(f"[DONE] Saved GRPO RLVR adapter to: {adapter_dir}")


if __name__ == "__main__":
    main()

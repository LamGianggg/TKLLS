#!/usr/bin/env python3
"""03_gen_pairs_and_orpo.py — Kich ban 4 (VeriPrefer): EDA Rejection Sampling -> ORPO Preference Alignment.

Che do:
  1) `generate`   : Sinh K ung vien RTL moi prompt, cham bang iverilog + VerilogLinter,
                    ghep cap (chosen=PASS, rejected=FAIL) va luu them cap sua loi cho KB3.
  2) `train-orpo` : Huan luyen ORPO tren 48GB VRAM (khong can reference model).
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


def cmd_generate(args: argparse.Namespace) -> None:
    import torch
    from peft import PeftModel
    from tqdm import tqdm
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

    rows = [json.loads(line) for line in args.prompts.read_text(encoding="utf-8").splitlines() if line.strip()]
    rows = rows[: args.max_prompts]

    tokenizer = AutoTokenizer.from_pretrained(args.model, trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "left"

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
    if args.adapter and Path(args.adapter).exists():
        model = PeftModel.from_pretrained(model, str(args.adapter))
    model.eval()

    pairs: list[dict] = []
    repair_extra: list[dict] = []

    for item in tqdm(rows, desc="EDA Rejection Sampling"):
        msgs = [
            {"role": "system", "content": SYSTEM_RTL},
            {"role": "user", "content": item["prompt"]},
        ]
        chat_prompt = tokenizer.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
        inputs = tokenizer(chat_prompt, return_tensors="pt").to(model.device)
        with torch.no_grad():
            outputs = model.generate(
                **inputs,
                max_new_tokens=args.max_new_tokens,
                do_sample=True,
                temperature=args.temperature,
                top_p=0.92,
                num_return_sequences=args.num_samples,
                pad_token_id=tokenizer.pad_token_id,
            )

        gen_start = inputs["input_ids"].shape[1]
        scored = []
        for seq in outputs:
            text = tokenizer.decode(seq[gen_start:], skip_special_tokens=True).strip()
            res = verify_candidate(text, expected_top=item.get("top", ""), reference_rtl=item.get("reference_rtl", ""))
            scored.append((res["reward"], res, text))

        scored.sort(key=lambda x: x[0], reverse=True)
        best_r, best_res, best_txt = scored[0]
        worst_r, worst_res, worst_txt = scored[-1]

        # Bat ca loi bien dich/lint/cong LAN loi logic tinh vi (sai du chi 1 chu ky mo phong vvp)
        chosen_txt = best_res["rtl"] if best_res["passed"] else (item.get("reference_rtl") or "")
        is_distinct = chosen_txt.strip() and (chosen_txt.strip() != worst_txt.strip())
        if is_distinct and (not worst_res["passed"]) and (
            best_res["passed"] or (worst_res.get("sim_ran") and not worst_res.get("sim_ok")) or (best_r - worst_r >= 0.15)
        ):
            pairs.append({
                "prompt": chat_prompt,
                "chosen": chosen_txt.strip(),
                "rejected": worst_txt.strip(),
                "error": worst_res["error"],
                "top": item.get("top", ""),
            })
            if worst_res["error"]:
                repair_extra.append({
                    "messages": [
                        {
                            "role": "system",
                            "content": (
                                "You are an expert Verilog-2001 RTL debugger for Altera Quartus II and Icarus Verilog. "
                                "Fix all syntax, lint, and functional bugs. Return ONLY the corrected Verilog-2001 module."
                            ),
                        },
                        {
                            "role": "user",
                            "content": (
                                f"Specification:\n{item['prompt']}\n\n"
                                f"Buggy RTL:\n{worst_txt.strip()}\n\n"
                                f"EDA Error / Feedback:\n{worst_res['error']}\n\n"
                                f"Return only the corrected IEEE 1364-2001 Verilog module."
                            ),
                        },
                        {"role": "assistant", "content": chosen_txt.strip()},
                    ]
                })

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as f:
        for p in pairs:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")

    repair_out = args.out.with_name("sft_repair_harvested.jsonl")
    with repair_out.open("w", encoding="utf-8") as f:
        for r in repair_extra:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    print(f"[DONE] Generated {len(pairs)} ORPO pairs -> {args.out}")
    print(f"[DONE] Harvested {len(repair_extra)} repair samples -> {repair_out}")


def cmd_train_orpo(args: argparse.Namespace) -> None:
    import torch
    from datasets import load_dataset
    from peft import LoraConfig, PeftModel, get_peft_model, prepare_model_for_kbit_training
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
    try:
        from trl.experimental.orpo import ORPOConfig, ORPOTrainer
    except ImportError:
        from trl import ORPOConfig, ORPOTrainer

    args.out.mkdir(parents=True, exist_ok=True)
    tokenizer = AutoTokenizer.from_pretrained(args.model, trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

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
        print(f"Loading SFT adapter for ORPO alignment: {args.adapter}")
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

    import dataclasses

    ds = load_dataset("json", data_files={"train": str(args.pairs)})["train"]
    valid_fields = {f.name for f in dataclasses.fields(ORPOConfig)}
    raw_cfg = dict(
        output_dir=str(args.out / "checkpoints"),
        beta=args.beta,
        learning_rate=args.lr,
        lr_scheduler_type="cosine",
        warmup_steps=0.08,
        num_train_epochs=args.epochs,
        per_device_train_batch_size=args.batch_size,
        gradient_accumulation_steps=args.grad_accum,
        max_length=args.max_len,
        max_prompt_length=args.max_prompt_len,
        bf16=True,
        optim="paged_adamw_8bit",
        logging_steps=10,
        save_strategy="epoch",
        save_total_limit=2,
        report_to="none",
    )
    orpo_cfg = ORPOConfig(**{k: v for k, v in raw_cfg.items() if k in valid_fields})

    trainer = ORPOTrainer(
        model=model,
        args=orpo_cfg,
        train_dataset=ds,
        processing_class=tokenizer,
    )
    res = trainer.train()
    adapter_dir = args.out / "adapter"
    trainer.model.save_pretrained(str(adapter_dir))
    tokenizer.save_pretrained(str(adapter_dir))
    (args.out / "orpo_metrics.json").write_text(
        json.dumps({"train_loss": float(res.training_loss), "pairs": len(ds), "beta": args.beta}, indent=2),
        encoding="utf-8",
    )
    print(f"[DONE] Saved ORPO adapter to: {adapter_dir}")


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("generate")
    g.add_argument("--model", type=str, default="Qwen/Qwen2.5-Coder-14B-Instruct")
    g.add_argument("--adapter", type=str, default="")
    g.add_argument("--prompts", type=Path, required=True)
    g.add_argument("--out", type=Path, required=True)
    g.add_argument("--num-samples", type=int, default=4)
    g.add_argument("--max-prompts", type=int, default=300)
    g.add_argument("--max-new-tokens", type=int, default=768)
    g.add_argument("--temperature", type=float, default=0.7)

    t = sub.add_parser("train-orpo")
    t.add_argument("--model", type=str, default="Qwen/Qwen2.5-Coder-14B-Instruct")
    t.add_argument("--adapter", type=str, default="")
    t.add_argument("--pairs", type=Path, required=True)
    t.add_argument("--out", type=Path, required=True)
    t.add_argument("--rank", type=int, default=32)
    t.add_argument("--beta", type=float, default=0.1)
    t.add_argument("--epochs", type=float, default=2.0)
    t.add_argument("--lr", type=float, default=3e-5)
    t.add_argument("--batch-size", type=int, default=1)
    t.add_argument("--grad-accum", type=int, default=8)
    t.add_argument("--max-len", type=int, default=2048)
    t.add_argument("--max-prompt-len", type=int, default=1024)

    args = ap.parse_args()
    if args.cmd == "generate":
        cmd_generate(args)
    else:
        cmd_train_orpo(args)


if __name__ == "__main__":
    main()

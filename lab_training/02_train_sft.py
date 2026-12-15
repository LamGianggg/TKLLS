#!/usr/bin/env python3
"""02_train_sft.py — Huan luyen SFT cho KB1 (BF16 LoRA / QLoRA), KB2 (Curriculum 2-Stage), KB3 (Multi-Adapter).

Tuong thich: Qwen2.5-Coder-14B-Instruct, Qwen3-14B, Gemma-3-12B-IT, Mistral-Nemo-12B-Instruct.
Khoa mac dinh CUDA_VISIBLE_DEVICES=2 (RTX 6000 Ada 48GB) neu chua dat bien moi truong.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

os.environ.setdefault("CUDA_VISIBLE_DEVICES", "2")
os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")

import torch
from datasets import load_dataset
from peft import LoraConfig, PeftModel, get_peft_model, prepare_model_for_kbit_training
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
from trl import SFTConfig, SFTTrainer


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", type=str, default="Qwen/Qwen2.5-Coder-14B-Instruct")
    ap.add_argument("--scenario", type=str, default="sft_bf16")
    ap.add_argument("--precision", choices=["bf16", "nf4"], default="bf16")
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--val", type=Path, default=None)
    ap.add_argument("--resume-adapter", type=Path, default=None, help="Adapter Pha 1 cho Curriculum Pha 2")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--rank", type=int, default=32)
    ap.add_argument("--alpha", type=int, default=64)
    ap.add_argument("--dropout", type=float, default=0.05)
    ap.add_argument("--epochs", type=float, default=3.0)
    ap.add_argument("--lr", type=float, default=1.2e-4)
    ap.add_argument("--batch-size", type=int, default=2)
    ap.add_argument("--grad-accum", type=int, default=8)
    ap.add_argument("--max-seq-len", type=int, default=2048)
    ap.add_argument("--use-dora", action="store_true", help="Bat DoRA thay cho LoRA thuong")
    ap.add_argument("--seed", type=int, default=2026)
    return ap.parse_args()


def main() -> None:
    args = parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    print(f"=== [{args.scenario}] Model={args.model} | Precision={args.precision} | GPU={os.environ.get('CUDA_VISIBLE_DEVICES')} ===")

    tokenizer = AutoTokenizer.from_pretrained(args.model, trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "right"

    attn_impl = "sdpa"
    try:
        import flash_attn  # noqa: F401
        attn_impl = "flash_attention_2"
    except ImportError:
        pass
    print(f"Attention implementation: {attn_impl}")

    model_kwargs = {
        "dtype": torch.bfloat16,
        "device_map": "auto",
        "attn_implementation": attn_impl,
        "trust_remote_code": True,
    }
    if args.precision == "nf4":
        model_kwargs["quantization_config"] = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.bfloat16,
            bnb_4bit_use_double_quant=True,
        )

    model = AutoModelForCausalLM.from_pretrained(args.model, **model_kwargs)
    model.config.use_cache = False
    if args.precision == "nf4":
        model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)
    else:
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})

    if args.resume_adapter and args.resume_adapter.exists():
        print(f"Resuming trainable LoRA adapter from: {args.resume_adapter}")
        model = PeftModel.from_pretrained(model, str(args.resume_adapter), is_trainable=True)
    else:
        lora_cfg = LoraConfig(
            r=args.rank,
            lora_alpha=args.alpha,
            lora_dropout=args.dropout,
            bias="none",
            task_type="CAUSAL_LM",
            use_dora=args.use_dora,
            target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
        )
        model = get_peft_model(model, lora_cfg)
    model.print_trainable_parameters()

    data_files = {"train": str(args.data)}
    if args.val and args.val.is_file():
        data_files["validation"] = str(args.val)
    ds = load_dataset("json", data_files=data_files)

    def format_chat(example):
        text = tokenizer.apply_chat_template(
            example["messages"],
            tokenize=False,
            add_generation_prompt=False,
        )
        return {"text": text}

    ds = ds.map(format_chat, remove_columns=[c for c in ds["train"].column_names if c != "text"])

    sft_cfg = SFTConfig(
        output_dir=str(args.out / "checkpoints"),
        num_train_epochs=args.epochs,
        per_device_train_batch_size=args.batch_size,
        per_device_eval_batch_size=args.batch_size,
        gradient_accumulation_steps=args.grad_accum,
        learning_rate=args.lr,
        lr_scheduler_type="cosine",
        warmup_steps=0.06,
        weight_decay=0.01,
        bf16=True,
        logging_steps=10,
        save_strategy="epoch",
        save_total_limit=2,
        eval_strategy="epoch" if "validation" in ds else "no",
        optim="paged_adamw_8bit",
        max_length=args.max_seq_len,
        dataset_text_field="text",
        packing=False,
        seed=args.seed,
        report_to="none",
    )

    trainer = SFTTrainer(
        model=model,
        args=sft_cfg,
        train_dataset=ds["train"],
        eval_dataset=ds.get("validation"),
        processing_class=tokenizer,
    )
    train_res = trainer.train()

    adapter_dir = args.out / "adapter"
    trainer.model.save_pretrained(str(adapter_dir))
    tokenizer.save_pretrained(str(adapter_dir))

    metrics = {
        "scenario": args.scenario,
        "base_model": args.model,
        "precision": args.precision,
        "rank": args.rank,
        "use_dora": args.use_dora,
        "train_samples": len(ds["train"]),
        "train_loss": float(train_res.training_loss),
        "global_step": int(train_res.global_step),
    }
    if "validation" in ds:
        eval_res = trainer.evaluate()
        metrics["eval_loss"] = float(eval_res.get("eval_loss", -1.0))

    (args.out / "train_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(json.dumps(metrics, indent=2))
    print(f"[DONE] Saved LoRA adapter to: {adapter_dir}")


if __name__ == "__main__":
    main()

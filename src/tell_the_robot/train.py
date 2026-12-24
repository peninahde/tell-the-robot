"""Train a LoRA adapter on the training split.

    uv run python -m tell_the_robot.train --tiny --out models/tiny     # setup check
    uv run python -m tell_the_robot.train --out adapters/robot         # full run

Each training input is exactly what the model sees at test time: the same prompt, then the
program and the end-of-reply token. The adapter is saved after every epoch, so the one to
evaluate can be chosen on validation.
"""

import argparse
import json
import logging
import platform
import random
import time
from pathlib import Path

from tell_the_robot.data_checks import CATEGORIES
from tell_the_robot.logging_setup import setup_logging
from tell_the_robot.prompts import VARIANTS, build_messages

logger = logging.getLogger("tell_the_robot.train")

SETTINGS = {"learning_rate": 2e-4, "lora_rank": 8, "lora_alpha": 16, "lora_dropout": 0.05,
            "target_modules": "all-linear", "batch_size": 1, "seed": 1932}


def tiny_subset(train: list[dict], per_category: int = 2) -> list[dict]:
    """A few examples of each kind, skipping the first, which the prompt already shows."""
    return [e for c in CATEGORIES for e in [r for r in train if r["category"] == c][1:per_category + 1]]


def encode(tokenizer, messages: list[dict], program: str) -> tuple[list[int], list[int]]:
    """Token ids and labels. Only the program and the end token are learned (-100 is ignored)."""
    prompt = tokenizer.apply_chat_template(messages, add_generation_prompt=True,
                                           enable_thinking=False, tokenize=True, return_dict=True)["input_ids"]
    target = tokenizer(program + tokenizer.eos_token, add_special_tokens=False)["input_ids"]
    return prompt + target, [-100] * len(prompt) + target


def main(argv: "list[str] | None" = None) -> int:
    parser = argparse.ArgumentParser(description="Train a LoRA adapter.")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--prompt", choices=VARIANTS, default="rules_chat_examples")
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--accumulate", type=int, default=4, help="examples per weight update")
    parser.add_argument("--tiny", action="store_true", help="two examples per category")
    parser.add_argument("--extra", type=Path, help="folder with more training and validation examples")
    args = parser.parse_args(argv)
    setup_logging()

    import torch
    from peft import LoraConfig, get_peft_model
    from tell_the_robot import model as base

    random.seed(SETTINGS["seed"])
    torch.manual_seed(SETTINGS["seed"])
    train = json.loads(Path("data/train.json").read_text(encoding="utf-8"))
    validation = json.loads(Path("data/validation.json").read_text(encoding="utf-8"))
    extra_train, extra_validation = [], []
    if args.extra:
        extra_train = json.loads((args.extra / "train.json").read_text(encoding="utf-8"))
        extra_validation = json.loads((args.extra / "validation.json").read_text(encoding="utf-8"))
    model, tokenizer = base.load()
    config = {k: SETTINGS[f"lora_{k}"] for k in ("alpha", "dropout")}
    model = get_peft_model(model, LoraConfig(
        r=SETTINGS["lora_rank"], lora_alpha=config["alpha"], lora_dropout=config["dropout"],
        target_modules=SETTINGS["target_modules"], task_type="CAUSAL_LM"))
    # Recompute activations in the backward pass instead of keeping them: less memory, slower.
    model.enable_input_require_grads()
    model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    trainable, total = model.get_nb_trainable_parameters()
    logger.info("training %d of %d weights", trainable, total)

    def batch(row):
        ids, labels = encode(tokenizer, build_messages(args.prompt, row["instruction"], train), row["program"])
        return {"input_ids": torch.tensor([ids], device=model.device),
                "labels": torch.tensor([labels], device=model.device)}

    examples = [batch(r) for r in (tiny_subset(train) if args.tiny else train + extra_train)]
    checks = [batch(r) for r in (validation[::6] if args.tiny else validation + extra_validation)]
    optimizer = torch.optim.AdamW((p for p in model.parameters() if p.requires_grad),
                                  lr=SETTINGS["learning_rate"])
    record = {"model": base.MODEL_ID, "revision": base.REVISION, "prompt": args.prompt,
              "settings": SETTINGS | {"epochs": args.epochs, "accumulate": args.accumulate},
              "tokenizer": {"eos_token": tokenizer.eos_token, "pad_token": tokenizer.pad_token,
                            "enable_thinking": False},
              "examples": len(examples), "extra": str(args.extra) if args.extra else None,
              "validation_examples": len(checks), "trainable_weights": trainable,
              "hardware": f"{platform.machine()}, {platform.system()} {platform.release()}, "
                          f"{model.device.type}, torch {torch.__version__}",
              "epochs": []}
    started, peak = time.perf_counter(), 0
    for epoch in range(1, args.epochs + 1):
        model.train()
        order = random.sample(examples, len(examples))
        losses = []
        for step, example in enumerate(order, 1):
            loss = model(**example, use_cache=False).loss
            (loss / args.accumulate).backward()
            losses.append(loss.item())
            if step % args.accumulate == 0 or step == len(order):
                optimizer.step()
                optimizer.zero_grad()
            if model.device.type == "mps":
                torch.mps.empty_cache()  # hand freed memory back to the Mac
                peak = max(peak, torch.mps.driver_allocated_memory())
        model.eval()
        with torch.no_grad():
            checked = [model(**example, use_cache=False).loss.item() for example in checks]
        record["epochs"].append({"epoch": epoch, "training_loss": sum(losses) / len(losses),
                                 "validation_loss": sum(checked) / len(checked),
                                 "seconds_so_far": time.perf_counter() - started,
                                 "gpu_memory_gb_between_steps": peak / 1e9})
        logger.info("epoch %(epoch)d: training loss %(training_loss).4f, validation loss "
                    "%(validation_loss).4f, %(seconds_so_far).0fs, %(gpu_memory_gb_between_steps).1f GB", record["epochs"][-1])
        model.save_pretrained(args.out / f"epoch_{epoch}")
        (args.out / "training_record.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

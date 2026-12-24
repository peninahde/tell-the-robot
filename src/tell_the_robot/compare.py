"""Run the original model and the adapted one on the same inputs, in one session.

    uv run python -m tell_the_robot.compare                     # the test set
    uv run python -m tell_the_robot.compare --split validation
    uv run python -m tell_the_robot.compare --show              # show saved results, run nothing

The adapted model is loaded once. The original is the same weights with the adapter switched
off, so prompt, decoding, output limit, precision and hardware are the same for both.
"""

import argparse
import json
import logging
import platform
import subprocess
from dataclasses import asdict
from pathlib import Path

from rich.console import Console

from tell_the_robot import model as base
from tell_the_robot.display import show_comparison
from tell_the_robot.logging_setup import setup_logging
from tell_the_robot.prompts import build_messages
from tell_the_robot.reply import program_line
from tell_the_robot.summary import Answer, summarize

logger = logging.getLogger("tell_the_robot.compare")

ADAPTER = "adapters/robot/epoch_2"  # chosen on validation
PROMPT = "rules_chat_examples"      # chosen on validation
VERSIONS = ("original", "adapted")


def hardware(device: str) -> str:
    chip = platform.processor()
    if platform.system() == "Darwin":
        chip = subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"],
                              capture_output=True, text=True).stdout.strip()
    return f"{chip}, {platform.system()} {platform.release()}, device {device}"


def main(argv: "list[str] | None" = None) -> int:
    parser = argparse.ArgumentParser(description="Compare the original and adapted model.")
    parser.add_argument("--split", choices=("validation", "test"), default="test")
    parser.add_argument("--adapter", default=ADAPTER)
    parser.add_argument("--show", action="store_true", help="show saved results without running")
    args = parser.parse_args(argv)
    setup_logging()
    rows = json.loads(Path(f"data/{args.split}.json").read_text(encoding="utf-8"))
    categories = [row["category"] for row in rows]
    path = Path("results") / f"comparison_{args.split}.json"
    if args.show:
        show_comparison(Console(), json.loads(path.read_text(encoding="utf-8")), categories)
        return 0

    train = json.loads(Path("data/train.json").read_text(encoding="utf-8"))
    record = json.loads((Path(args.adapter).parent / "training_record.json").read_text(encoding="utf-8"))
    model, tokenizer = base.load(args.adapter)
    base.generate(model, tokenizer, build_messages(PROMPT, "Turn left.", train))  # warm up, not timed

    answers = {version: [] for version in VERSIONS}
    replies = {version: [] for version in VERSIONS}
    for number, row in enumerate(rows, 1):
        messages = build_messages(PROMPT, row["instruction"], train)
        for version in VERSIONS:
            if version == "original":
                with model.disable_adapter():
                    reply, seconds = base.generate(model, tokenizer, messages)
            else:
                reply, seconds = base.generate(model, tokenizer, messages)
            replies[version].append(reply)
            answers[version].append(
                Answer(row["instruction"], row["program"], program_line(reply), seconds))

    summaries = {version: summarize(answers[version]) for version in VERSIONS}
    report = {"model": base.MODEL_ID, "revision": base.REVISION, "adapter": args.adapter,
              "prompt": PROMPT, "messages": build_messages(PROMPT, "", train)[:-1],
              "decoding": base.DECODING, "precision": str(model.dtype), "split": args.split,
              "hardware": hardware(model.device.type),
              "training_seconds": record["epochs"][-1]["seconds_so_far"]}
    for version, summary in summaries.items():
        failed = [index + 1 for index, a in enumerate(answers[version]) if a in summary.failed]
        report[version] = {"correct": summary.correct, "count": summary.count, "score": summary.score,
                           "average_seconds": summary.average_seconds, "failed": failed,
                           "answers": [asdict(a) | {"reply": r, "correct": a not in summary.failed}
                                       for a, r in zip(answers[version], replies[version])]}
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    logger.info("saved %s", path)
    show_comparison(Console(), report, categories)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

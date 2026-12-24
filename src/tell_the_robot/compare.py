"""Run the original model and the adapted one on the same inputs, in one session.

    uv run python -m tell_the_robot.compare                     # the test set
    uv run python -m tell_the_robot.compare --split validation
    uv run python -m tell_the_robot.compare --show              # show saved results, run nothing
    uv run python -m tell_the_robot.compare --three --data data/v2   # original, version 1 and 2

The base weights are loaded once. The original is those weights with the adapters switched off,
so prompt, decoding, output limit, precision and hardware are the same for every version.
"""

import argparse
import json
import logging
import platform
import subprocess
from contextlib import nullcontext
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
ADAPTER_V2 = "adapters/robot_v2/epoch_2"  # chosen on validation
PROMPT_V2 = "casual_chat_examples"        # states the casual meanings; the same for all three
TWO = (("original", "Original"), ("adapted", "Adapted"))
THREE = (("original", "Original"), ("v1", "Version 1"), ("v2", "Version 2"))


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
    parser.add_argument("--data", type=Path, default=Path("data"), help="folder of the split")
    parser.add_argument("--three", action="store_true",
                        help="original, version 1 and version 2 on the casual prompt")
    parser.add_argument("--show", action="store_true", help="show saved results without running")
    args = parser.parse_args(argv)
    setup_logging()
    rows = json.loads((args.data / f"{args.split}.json").read_text(encoding="utf-8"))
    categories = [row["category"] for row in rows]
    split = args.split if args.data == Path("data") else f"{args.data.name}_{args.split}"
    versions = THREE if args.three else TWO
    prompt = PROMPT_V2 if args.three else PROMPT
    path = Path("results") / f"comparison_{split}{'_three' if args.three else ''}.json"
    if args.show:
        show_comparison(Console(), json.loads(path.read_text(encoding="utf-8")), categories)
        return 0

    train = json.loads(Path("data/train.json").read_text(encoding="utf-8"))
    adapters = {"v1": args.adapter, "v2": ADAPTER_V2} if args.three else {"adapted": args.adapter}
    seconds_trained = {
        name: json.loads((Path(folder).parent / "training_record.json").read_text(
            encoding="utf-8"))["epochs"][-1]["seconds_so_far"]
        for name, folder in adapters.items()}
    first, *others = adapters
    model, tokenizer = base.load(adapters[first])
    names = {first: "default"}
    for name in others:
        model.load_adapter(adapters[name], adapter_name=name)
        names[name] = name
    model.eval()
    base.generate(model, tokenizer, build_messages(prompt, "Turn left.", train))  # warm up, not timed

    answers = {version: [] for version, _ in versions}
    replies = {version: [] for version, _ in versions}
    for number, row in enumerate(rows, 1):
        messages = build_messages(prompt, row["instruction"], train)
        for version, _ in versions:
            if version != "original":
                model.set_adapter(names[version])
            with model.disable_adapter() if version == "original" else nullcontext():
                reply, seconds = base.generate(model, tokenizer, messages)
            replies[version].append(reply)
            answers[version].append(
                Answer(row["instruction"], row["program"], program_line(reply), seconds))
        logger.info("%d/%d compared", number, len(rows))

    summaries = {version: summarize(answers[version]) for version, _ in versions}
    report = {"model": base.MODEL_ID, "revision": base.REVISION,
              "adapter": adapters if args.three else args.adapter,
              "prompt": prompt, "messages": build_messages(prompt, "", train)[:-1],
              "decoding": base.DECODING, "precision": str(model.dtype), "split": split,
              "hardware": hardware(model.device.type),
              "versions": [list(pair) for pair in versions],
              "training_seconds": seconds_trained if args.three else seconds_trained["adapted"]}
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

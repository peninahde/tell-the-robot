"""Run a model over one split and save every answer with its summary.

    uv run python -m tell_the_robot.evaluate --prompt rules
"""

import argparse
import json
import logging
from dataclasses import asdict
from pathlib import Path

from tell_the_robot import model as base
from tell_the_robot.logging_setup import setup_logging
from tell_the_robot.prompts import VARIANTS, build_messages
from tell_the_robot.reply import program_line
from tell_the_robot.summary import Answer, summarize
from tell_the_robot.train import tiny_subset

logger = logging.getLogger("tell_the_robot.evaluate")


def main(argv: "list[str] | None" = None) -> int:
    parser = argparse.ArgumentParser(description="Score a model on one split.")
    parser.add_argument("--prompt", choices=VARIANTS, required=True)
    parser.add_argument("--split", choices=("validation", "test"), default="validation")
    parser.add_argument("--data", type=Path, default=Path("data"),
                        help="folder of the split to score; worked examples always come from data/")
    parser.add_argument("--adapter", help="folder of a trained adapter; omit for the original model")
    parser.add_argument("--tiny", action="store_true", help="only the tiny training examples")
    args = parser.parse_args(argv)
    setup_logging()

    train = json.loads(Path("data/train.json").read_text(encoding="utf-8"))
    rows = json.loads((args.data / f"{args.split}.json").read_text(encoding="utf-8"))
    if args.tiny:
        rows = tiny_subset(train)
    split = "tiny" if args.tiny else args.split  # "tiny" is a few training examples
    if args.data != Path("data"):
        split = f"{args.data.name}_{split}"  # never overwrite the version 1 results
    model, tokenizer = base.load(args.adapter)
    answers, replies = [], []
    for number, row in enumerate(rows, 1):
        reply, seconds = base.generate(model, tokenizer,
                                       build_messages(args.prompt, row["instruction"], train))
        replies.append(reply)
        answers.append(Answer(row["instruction"], row["program"], program_line(reply), seconds))
        logger.info("%d/%d %.1fs input=%r output=%r", number, len(rows), seconds,
                    row["instruction"], reply[:200])

    summary = summarize(answers)
    report = {"model": base.MODEL_ID, "revision": base.REVISION, "adapter": args.adapter,
              "prompt": args.prompt, "system_prompt": build_messages(args.prompt, "", train)[:-1],
              "decoding": base.DECODING, "split": split,
              "count": summary.count, "correct": summary.correct, "score": summary.score,
              "average_seconds": summary.average_seconds,
              "answers": [asdict(a) | {"reply": r, "correct": a not in summary.failed}
                          for a, r in zip(answers, replies)]}
    who = "original"
    if args.adapter:
        run, epoch = Path(args.adapter).parent.name, Path(args.adapter).name
        # "robot" is the version 1 run, whose result files are named by epoch alone
        who = f"adapted_{epoch}" if run == "robot" else f"adapted_{run}_{epoch}"
    path = Path("results") / f"{who}_{args.prompt}_{split}_first_line.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    logger.info("%s on %s: %d of %d correct, %.1fs per input; saved %s", args.prompt, split,
                summary.correct, summary.count, summary.average_seconds, path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Version 2 data: casual wording. The test and validation sets are written first and locked.

    uv run python -m tell_the_robot.casual --splits test validation

A new example is kept only if nothing already in data/ behaves the same way, so no casual
test example can have been trained on.
"""

import argparse
import json
import logging
import random
import urllib.error
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from tell_the_robot import generate as g
from tell_the_robot.data_checks import CATEGORIES, Example, check_examples
from tell_the_robot.data_checks import _subject as subject_of
from tell_the_robot.logging_setup import setup_logging
from tell_the_robot.verify import MODEL as CHECKER_MODEL
from tell_the_robot.verify import call_checker, check_labels, review_report

logger = logging.getLogger("tell_the_robot.casual")

PER_CATEGORY = {"test": 5, "validation": 4, "train": 10}  # 30 / 24 / 60 over six categories
MAX_CALLS = 20

# What casual words mean, as agreed before any casual data existed
CASUAL_RULES = """Casual wording:
- A step count with no other verb moves forward: "go 3", "forward 3", "up 3" and "move up 3" mean MOVE MOVE MOVE.
- No count means one square.
- A bare "left" or "right" only turns. With a verb of movement ("go", "move", "walk", "head"), \
turn that way and then move forward: "go left 2" is LEFT MOVE MOVE.
- "back" or "back up" moves backward without turning.
- "turn around" is LEFT LEFT.
- "down" is not something the robot understands: IMPOSSIBLE."""

STYLE = """Write the way a person types quickly to a robot: short, informal, lowercase, few words, \
shorthand such as "fwd", "then" or commas, the odd typo. Never a full formal sentence.
Each instruction must have only one reasonable meaning under the rules above.
For IMPOSSIBLE, "request" names the unsupported thing in a few words (such as "jump"); \
otherwise "request" is an empty string."""

# Phrases we had already watched version 1 fail on, so they cannot count as fresh
SEEN_ALREADY = ("move left until you hit the wall", "spin", "walk right", "up", "right", "move right",
                "up 2", "move four spaces up", "move uop 3")


def system_prompt() -> str:
    start = g.SYSTEM_PROMPT.index("Write natural instructions")
    return f"{g.SYSTEM_PROMPT[:start]}{CASUAL_RULES}\n\n{STYLE}"


# Training only: what version 1 got wrong on the casual validation set
TRAIN_NOTE = """Use "go left", "go right", "move left", "move right", "up 2" and shape words \
(square, rectangle, U shape) often, on their own and inside longer requests."""


def build_messages(category: str, batch: int, training: bool = False) -> list[dict]:
    messages = g.build_messages(category, batch)
    system = f"{system_prompt()}\n{TRAIN_NOTE}" if training else system_prompt()
    return [{"role": "system", "content": system}, messages[1]]


def _wording(text: str) -> str:
    return "".join(c for c in text.lower() if c.isalnum())


def collect(ask, splits: list[str], existing: list[Example], same_split: list[Example] = (),
            max_calls: int = MAX_CALLS) -> tuple[dict[str, list[Example]], dict]:
    """New examples for `splits`, none sharing a behaviour or wording with `existing` or each other.

    `same_split` holds earlier examples of the split being written: a new wording of one of
    their behaviours is welcome, a repeated wording is not.
    """
    taken = {subject_of(e) for e in existing}
    wordings = {_wording(e.instruction) for e in [*existing, *same_split]}
    wordings |= {_wording(p) for p in SEEN_ALREADY}
    results = {split: [] for split in splits}
    usage = {"calls": 0, "cost_usd": 0.0}
    for category in CATEGORIES:
        wanted = sum(PER_CATEGORY[split] for split in splits)
        collected, batch = [], 0
        while len(collected) < wanted:
            if usage["calls"] >= max_calls:
                raise g.GenerationError(f"call limit of {max_calls} reached while writing {category}")
            usage["calls"] += 1
            batch += 1
            try:
                response = ask(build_messages(category, batch - 1, "train" in splits))
                items = json.loads(response["choices"][0]["message"]["content"])["examples"]
                found = [g.usable(item, category) for item in items]
            except (urllib.error.URLError, TimeoutError, KeyError, TypeError,
                    AttributeError, json.JSONDecodeError):
                logger.exception("call %d for %s gave no usable reply", usage["calls"], category)
                continue
            usage["cost_usd"] += response.get("usage", {}).get("cost", 0.0)
            for example in filter(None, found):
                subject, wording = subject_of(example), _wording(example.instruction)
                if subject not in taken and wording not in wordings:
                    taken.add(subject)
                    wordings.add(wording)
                    collected.append(example)
            logger.info("call %d: %s has %d of %d", usage["calls"], category,
                        min(len(collected), wanted), wanted)
        random.Random(g.SPLIT_SEED).shuffle(collected)
        for split in splits:
            results[split] += [collected.pop() for _ in range(PER_CATEGORY[split])]
    return results, usage


def _load(path: Path) -> list[Example]:
    return [Example(**row) for row in json.loads(path.read_text(encoding="utf-8"))]


def main(argv: "list[str] | None" = None) -> int:
    parser = argparse.ArgumentParser(description="Write casual-wording examples into data/v2.")
    parser.add_argument("--splits", nargs="+", choices=tuple(PER_CATEGORY), required=True)
    args = parser.parse_args(argv)
    setup_logging()
    out = Path("data/v2")
    try:
        if any((out / f"{split}.json").exists() for split in args.splits):
            raise g.GenerationError(f"{out} already has these splits; they are locked")
        api_key = g.read_api_key()
        paths = [path for path in [*Path("data").glob("*.json"), *out.glob("*.json")]
                 if path.stem in PER_CATEGORY]
        same_split = [e for path in paths if path.stem == "train" and "train" in args.splits
                      for e in _load(path)]
        existing = [e for path in paths if not (path.stem == "train" and "train" in args.splits)
                    for e in _load(path)]
        results, usage = collect(lambda m: g.call_openrouter(m, api_key), args.splits, existing,
                                 same_split)
    except g.GenerationError as error:
        logger.error("%s", error)
        return 1

    problems = check_examples(results)
    if problems:
        logger.error("the new data failed the checks:\n%s", "\n".join(problems))
        return 1
    out.mkdir(parents=True, exist_ok=True)
    flagged, cost = {}, 0.0
    checker_rules = CASUAL_RULES + "\n\nAnswer every numbered instruction with its number and one program."
    from tell_the_robot.verify import CHECKER_PROMPT

    def ask_checker(messages):
        system = CHECKER_PROMPT.replace(
            "Answer every numbered instruction with its number and one program.", checker_rules)
        return call_checker([{"role": "system", "content": system}, messages[1]], api_key)

    for split, examples in results.items():
        rows = [asdict(e) for e in examples]
        (out / f"{split}.json").write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
        flagged[split], spent = check_labels(rows, ask_checker)
        cost += spent
    (out / f"review_{'_'.join(args.splits)}.md").write_text(review_report(flagged), encoding="utf-8")
    record = {"model": g.MODEL, "settings": g.SETTINGS, "checker": CHECKER_MODEL,
              "generated_at": datetime.now(timezone.utc).isoformat(), "system_prompt": build_messages("simple", 0, "train" in args.splits)[0]["content"],
              "category_briefs": g.CATEGORY_BRIEFS, "focus": g.FOCUS, "usage": usage,
              "checker_cost_usd": cost}
    (out / f"generation_{'_'.join(args.splits)}.json").write_text(
        json.dumps(record, indent=2) + "\n", encoding="utf-8")
    logger.info("saved %s; writer $%.4f, checker $%.4f",
                {s: len(e) for s, e in results.items()}, usage["cost_usd"], cost)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

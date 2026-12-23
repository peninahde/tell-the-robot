"""Ask a strong LLM for instruction/program pairs and split them into train, validation and test.

    uv run python -m tell_the_robot.generate --dry-run   # show the model, prompt and limits
    uv run python -m tell_the_robot.generate             # make the paid calls

Every program is checked with our own parser and simulator. Examples about the same
behaviour (or the same impossible request) are kept together in one split.
"""

import argparse
import json
import logging
import os
import random
import urllib.error
import urllib.request
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from tell_the_robot.data_checks import CATEGORIES, Example, check_examples, check_sizes
from tell_the_robot.data_checks import _subject as subject_of
from tell_the_robot.logging_setup import setup_logging
from tell_the_robot.parser import If, Repeat, Until, parse_program

logger = logging.getLogger("tell_the_robot.generate")

API_URL = "https://openrouter.ai/api/v1/chat/completions"
MODEL = "deepseek/deepseek-v4.1-flash-1214"
PRICE_PER_MILLION = {"prompt": 0.019, "completion": 0.130}  # US dollars, 2026-12-23
SETTINGS = {"temperature": 0.9, "max_tokens": 4000, "reasoning": {"enabled": False}}

PER_CATEGORY = {"test": 8, "validation": 6, "train": 40}  # 48 / 36 / 240 over six categories
BATCH_SIZE = 20
MAX_PER_SUBJECT = 2  # more paraphrases of one thing would only teach repetition
MAX_CALLS = 60
SPLIT_SEED = 1932

SYSTEM_PROMPT = """You write training data for a model that turns one English instruction into a \
program for a robot on a square grid. The model never sees the map.

The language:
MOVE (forward one square), BACK (backward one square, no turning), LEFT, RIGHT (turn on the spot)
REPEAT n { ... }   n is 2 to 20
UNTIL condition { ... }   repeat the block until the condition is true
IF condition { ... }   and   IF condition { ... } ELSE { ... }
Conditions: WALL_AHEAD, WALL_LEFT, WALL_RIGHT, NOT condition. A wall is the grid edge or a blocked square.
IMPOSSIBLE (alone) when the robot cannot do what was asked.

Rules:
- Vague amounts ("a bit", "a few") are IMPOSSIBLE.
- A square with no turn direction given turns right.
- Moving into a wall does nothing. Never write a loop that could run forever.
- The program must do exactly what the instruction says, on any grid. No extra commands.
- Never add an IF, UNTIL or condition that the instruction does not state. "Only if it is clear" \
must be checked right before each step it applies to, facing the way the robot will go.
- "Back up until ..." repeats BACK inside the loop: UNTIL condition { BACK }. Never write MOVE there.
- A shape described in full is drawn in full: every side, as many times as asked. A rectangle has \
four sides. Every step and turn the instruction mentions appears in the program, and nothing else.
- Only write instructions that can be read one way. Never use "a couple", "whole thing" or \
"repeat this until".

Write natural instructions, varied in wording and length, as different people would say them.
For IMPOSSIBLE, "request" names the unsupported thing in a few words (such as "jump"); \
otherwise "request" is an empty string."""

CATEGORY_BRIEFS = {
    "simple": "only MOVE, BACK, LEFT and RIGHT, with no blocks. Vary the length from 1 to 6 commands.",
    "repeat": "use REPEAT, with no UNTIL or IF. At least 14 of the 20 must repeat two or more commands "
              "together: squares, rectangles, stairs, zigzags, U-shaped paths, nested repeats. Describe "
              "the shape or pattern the way a person would. Vary counts and what comes before and after.",
    "until": "use UNTIL, with no IF. Vary the condition and add different turns or steps before and after.",
    "if": "use IF, sometimes with ELSE, with no UNTIL. Vary the condition and both blocks.",
    "combined": "combine at least two of REPEAT, UNTIL and IF.",
    "impossible": "things this robot cannot do, or vague amounts. The program is IMPOSSIBLE. "
                  "Give every example a different request.",
}

SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["examples"],
    "properties": {"examples": {"type": "array", "items": {
        "type": "object", "additionalProperties": False,
        "required": ["instruction", "program", "request"],
        "properties": {key: {"type": "string"} for key in ("instruction", "program", "request")},
    }}},
}


class GenerationError(RuntimeError):
    """The data could not be generated."""


def build_messages(category: str, used: list[str]) -> list[dict]:
    """The prompt for one batch. `used` are programs or requests we already have."""
    request = f"Write {BATCH_SIZE} examples of this kind: {CATEGORY_BRIEFS[category]}"
    if used:
        request += "\nUse different ones from these:\n" + "\n".join(used)
    return [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": request}]


def _kinds(program: tuple) -> set[type]:
    """Which block types appear anywhere in a parsed program."""
    found = set()
    for command in program:
        if isinstance(command, (Repeat, Until, If)):
            found.add(type(command))
            found |= _kinds(command.body)
            if isinstance(command, If):
                found |= _kinds(command.otherwise or ())
    return found


def fits_category(category: str, program: "tuple | str") -> bool:
    if category == "impossible" or isinstance(program, str):
        return category == "impossible" and isinstance(program, str)
    kinds = _kinds(program)
    return {
        "simple": not kinds,
        "repeat": kinds == {Repeat},
        "until": Until in kinds and If not in kinds,
        "if": If in kinds and Until not in kinds,
        "combined": len(kinds) >= 2,
    }[category]


def usable(item: dict, category: str) -> "Example | None":
    """The generated item as an Example, or None (with a logged reason) if it is unusable."""
    example = Example(item["instruction"].strip(), " ".join(item["program"].split()), category,
                      item["request"].strip() if category == "impossible" else "")
    try:
        subject_of(example)  # rejects broken, never-ending and unnamed impossible examples
        if not example.instruction or not fits_category(category, parse_program(example.program)):
            raise ValueError("does not fit its category")
    except ValueError as error:
        logger.info("dropped %s example %r: %s", category, example.instruction, error)
        return None
    return example


def assign_splits(examples: list[Example]) -> "dict[str, list[Example]] | None":
    """Fill test, validation and train, never dividing a subject. None if there are too few."""
    groups = {}
    for example in examples:
        group = groups.setdefault(subject_of(example), [])
        if len(group) < MAX_PER_SUBJECT:
            group.append(example)
    order = list(groups.values())
    random.Random(SPLIT_SEED).shuffle(order)

    splits = {split: [] for split in PER_CATEGORY}
    for split, wanted in PER_CATEGORY.items():
        while wanted and order:
            taken = order.pop()[:wanted]  # leftovers of a cut group are not used anywhere
            splits[split] += taken
            wanted -= len(taken)
        if wanted:
            return None
    return splits


def call_openrouter(messages: list[dict], api_key: str) -> dict:
    """One chat completion. Returns the decoded response."""
    body = {"model": MODEL, "messages": messages, **SETTINGS,
            "response_format": {"type": "json_schema", "json_schema": {
                "name": "examples", "strict": True, "schema": SCHEMA}},
            "usage": {"include": True}}
    request = urllib.request.Request(
        API_URL, data=json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=180) as response:
        return json.load(response)


def generate(ask, max_calls: int = MAX_CALLS) -> tuple[dict[str, list[Example]], dict]:
    """Collect examples with `ask(messages)` until every split can be filled."""
    splits = {split: [] for split in PER_CATEGORY}
    usage = {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0, "cost_usd": 0.0}
    seen_wordings = set()
    for category in CATEGORIES:
        collected, chosen = [], None
        # REPEAT 2 { MOVE } behaves like MOVE MOVE: skip what an earlier category already placed
        placed = {subject_of(e) for examples in splits.values() for e in examples}
        while chosen is None:
            if usage["calls"] >= max_calls:
                raise GenerationError(f"call limit of {max_calls} reached while writing {category}")
            used = sorted({e.request if category == "impossible" else e.program for e in collected})
            usage["calls"] += 1
            try:
                response = ask(build_messages(category, used))
                items = json.loads(response["choices"][0]["message"]["content"])["examples"]
                found = [usable(item, category) for item in items]
            except (urllib.error.URLError, TimeoutError, KeyError, TypeError,
                    AttributeError, json.JSONDecodeError):
                logger.exception("call %d for %s gave no usable reply", usage["calls"], category)
                continue
            for key in ("prompt_tokens", "completion_tokens"):
                usage[key] += response.get("usage", {}).get(key, 0)
            usage["cost_usd"] += response.get("usage", {}).get("cost", 0.0)
            for example in filter(None, found):
                wording = "".join(c for c in example.instruction.lower() if c.isalnum())
                if wording not in seen_wordings:
                    seen_wordings.add(wording)
                    collected.append(example)
            chosen = assign_splits([e for e in collected if subject_of(e) not in placed])
            logger.info("call %d: %s has %d usable examples", usage["calls"], category, len(collected))
        for split, examples in chosen.items():
            splits[split] += examples

    problems = check_sizes(splits) + check_examples(splits)
    if problems:
        raise GenerationError("generated data failed the checks:\n" + "\n".join(problems))
    return splits, usage


def save(splits: dict[str, list[Example]], usage: dict, folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for split, examples in splits.items():
        text = json.dumps([asdict(e) for e in examples], indent=2, ensure_ascii=False)
        (folder / f"{split}.json").write_text(text + "\n", encoding="utf-8")
    record = {"model": MODEL, "settings": SETTINGS, "generated_at": datetime.now(timezone.utc).isoformat(),
              "system_prompt": SYSTEM_PROMPT, "category_briefs": CATEGORY_BRIEFS,
              "batch_size": BATCH_SIZE, "max_per_subject": MAX_PER_SUBJECT,
              "split_seed": SPLIT_SEED, "usage": usage}
    (folder / "generation.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")


def read_api_key(env_file: Path = Path(".env")) -> str:
    if key := os.environ.get("OPENROUTER_API_KEY"):
        return key
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "OPENROUTER_API_KEY" and value.strip():
                return value.strip().strip("\"'")
    raise GenerationError("no OPENROUTER_API_KEY: copy .env.example to .env and add your key")


def dry_run_report() -> str:
    worst = MAX_CALLS * (2000 * PRICE_PER_MILLION["prompt"]
                         + SETTINGS["max_tokens"] * PRICE_PER_MILLION["completion"]) / 1_000_000
    total = {split: count * len(CATEGORIES) for split, count in PER_CATEGORY.items()}
    lines = [f"Model: {MODEL}", f"Settings: {SETTINGS}", f"Target sizes: {total}",
             f"At most {MAX_CALLS} calls, about ${worst:.3f} at the very most", "",
             "--- system prompt ---", SYSTEM_PROMPT, "", "--- one request per category ---"]
    lines += [build_messages(category, [])[1]["content"] for category in CATEGORIES]
    return "\n".join(lines)


def main(argv: "list[str] | None" = None) -> int:
    parser = argparse.ArgumentParser(description="Generate the three data splits with an LLM.")
    parser.add_argument("--dry-run", action="store_true", help="show the prompt and limits; call nothing")
    parser.add_argument("--out", type=Path, default=Path("data"), help="output folder (default: data)")
    args = parser.parse_args(argv)
    if args.dry_run:
        print(dry_run_report())
        return 0

    setup_logging()
    try:
        if (args.out / "test.json").exists():
            raise GenerationError(f"{args.out} already has data; move it away before generating again")
        api_key = read_api_key()
        splits, usage = generate(lambda messages: call_openrouter(messages, api_key))
    except GenerationError as error:
        logger.error("%s", error)
        return 1
    save(splits, usage, args.out)
    logger.info("saved %s to %s; usage %s",
                {split: len(examples) for split, examples in splits.items()}, args.out, usage)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Have a second model check the generated labels, and list the ones to look at by hand.

    uv run python -m tell_the_robot.verify

The checker sees only each instruction and writes its own program. Our simulator compares
it with the dataset's program. Disagreements are written to data/review.md. The data is
never changed here: a person decides who is right.
"""

import argparse
import json
import logging
import urllib.error
import urllib.request
from pathlib import Path

from tell_the_robot.generate import API_URL, SYSTEM_PROMPT, GenerationError, read_api_key
from tell_the_robot.logging_setup import setup_logging
from tell_the_robot.parser import ProgramError, parse_program
from tell_the_robot.scorer import behaviour_of

logger = logging.getLogger("tell_the_robot.verify")

MODEL = "mistralai/mistral-5-flash"  # not the model that wrote the data, nor the one we train
SETTINGS = {"temperature": 0.0, "max_tokens": 8000, "reasoning": {"effort": "low"}}
BATCH_SIZE = 10
SPLITS = ("test", "validation", "train")

# The same language and rules the data was written for, without the data-writing task.
CHECKER_PROMPT = (
    "You turn English instructions into programs for a robot on a square grid. "
    "The model never sees the map.\n\n"
    + SYSTEM_PROMPT[SYSTEM_PROMPT.index("The language:"):SYSTEM_PROMPT.index("Write natural instructions")]
    + "Answer every numbered instruction with its number and one program."
)

SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["answers"],
    "properties": {"answers": {"type": "array", "items": {
        "type": "object", "additionalProperties": False, "required": ["number", "program"],
        "properties": {"number": {"type": "integer"}, "program": {"type": "string"}},
    }}},
}


def call_checker(messages: list[dict], api_key: str) -> dict:
    body = {"model": MODEL, "messages": messages, **SETTINGS, "usage": {"include": True},
            "response_format": {"type": "json_schema", "json_schema": {
                "name": "answers", "strict": True, "schema": SCHEMA}}}
    request = urllib.request.Request(
        API_URL, data=json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=300) as response:
        return json.load(response)


def agrees(expected: str, answer: str) -> bool:
    """Same behaviour on every test grid, however differently the two are written."""
    try:
        theirs = behaviour_of(parse_program(answer))
    except ProgramError:
        return False
    return theirs is not None and theirs == behaviour_of(parse_program(expected))


def check_labels(examples: list[dict], ask) -> tuple[list[dict], float]:
    """Return the examples the checker disagrees with (or did not answer) and the cost."""
    flagged, cost = [], 0.0
    for start in range(0, len(examples), BATCH_SIZE):
        batch = examples[start:start + BATCH_SIZE]
        numbered = "\n".join(f"{i}. {e['instruction']}" for i, e in enumerate(batch, 1))
        answers = {}
        try:
            response = ask([{"role": "system", "content": CHECKER_PROMPT},
                            {"role": "user", "content": numbered}])
            cost += response.get("usage", {}).get("cost", 0.0)
            content = json.loads(response["choices"][0]["message"]["content"])
            answers = {a["number"]: a["program"] for a in content["answers"]}
        except (urllib.error.URLError, TimeoutError, KeyError, TypeError,
                AttributeError, json.JSONDecodeError):
            logger.exception("no usable reply for examples %d to %d", start + 1, start + len(batch))
        for number, example in enumerate(batch, 1):
            answer = answers.get(number, "")
            if not agrees(example["program"], answer):
                flagged.append({**example, "index": start + number - 1, "checker": answer})
        logger.info("checked %d of %d, %d flagged so far",
                    start + len(batch), len(examples), len(flagged))
    return flagged, cost


def review_report(results: dict[str, list[dict]]) -> str:
    lines = ["# Labels to check by hand", "",
             f"The checker ({MODEL}) disagreed with these. Either side may be wrong.", ""]
    for split, flagged in results.items():
        lines += [f"## {split}: {len(flagged)} flagged", ""]
        for item in flagged:
            lines += [f"- **{split} {item['index']}** ({item['category']}): {item['instruction']}",
                      f"  - dataset: `{item['program']}`",
                      f"  - checker: `{item['checker'] or '(no answer)'}`"]
        lines.append("")
    return "\n".join(lines)


def main(argv: "list[str] | None" = None) -> int:
    parser = argparse.ArgumentParser(description="Check the generated labels with a second model.")
    parser.add_argument("--data", type=Path, default=Path("data"), help="folder with the splits")
    args = parser.parse_args(argv)
    setup_logging()
    try:
        api_key = read_api_key()
        data = {split: json.loads((args.data / f"{split}.json").read_text(encoding="utf-8"))
                for split in SPLITS}
    except (GenerationError, FileNotFoundError) as error:
        logger.error("%s", error)
        return 1
    results, total = {}, 0.0
    for split, examples in data.items():
        results[split], cost = check_labels(examples, lambda messages: call_checker(messages, api_key))
        total += cost
    (args.data / "review.md").write_text(review_report(results), encoding="utf-8")
    logger.info("flagged %s; cost $%.4f; see %s",
                {split: len(items) for split, items in results.items()}, total, args.data / "review.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

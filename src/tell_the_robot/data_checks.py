"""Check the generated datasets before anything is trained or tested on them."""

import re
from dataclasses import dataclass

from tell_the_robot.parser import IMPOSSIBLE, ProgramError, parse_program
from tell_the_robot.scorer import behaviour_of

CATEGORIES = ("simple", "repeat", "until", "if", "combined", "impossible")
SPLIT_SIZES = {"train": (100, 300), "validation": (20, None), "test": (30, None)}


@dataclass(frozen=True)
class Example:
    instruction: str
    program: str
    category: str
    request: str = ""  # for IMPOSSIBLE examples: names the thing that was asked for


def check_sizes(splits: dict[str, list[Example]]) -> list[str]:
    """Return one message for every split that is missing, too small or too large."""
    problems = []
    for split, (smallest, largest) in SPLIT_SIZES.items():
        size = len(splits.get(split, []))
        if size < smallest or (largest is not None and size > largest):
            allowed = f"{smallest} to {largest}" if largest else f"at least {smallest}"
            problems.append(f"{split} has {size} examples, it needs {allowed}")
    return problems


def check_examples(splits: dict[str, list[Example]]) -> list[str]:
    """Return one message for every bad, repeated or leaked example. Empty means clean."""
    problems = []
    wordings = set()
    first_split = {}  # what an example is about -> the split it was first seen in
    for split, examples in splits.items():
        for example in examples:
            where = f"{split}: {example.instruction!r}"
            if example.category not in CATEGORIES:
                problems.append(f"{where} has unknown category {example.category!r}")

            wording = " ".join(re.findall(r"[a-z0-9]+", example.instruction.lower()))
            if wording in wordings:
                problems.append(f"{where} is a repeated instruction")
            wordings.add(wording)

            try:
                subject = _subject(example)
            except ValueError as error:
                problems.append(f"{where} {error}")
                continue
            earlier = first_split.setdefault(subject, split)
            if earlier != split:
                kind = "request " + repr(example.request) if example.request else "behaviour"
                problems.append(f"{where} shares its {kind} between {earlier} and {split}")

        missing = set(CATEGORIES) - {example.category for example in examples}
        if missing:
            problems.append(f"{split} has no examples of: {', '.join(sorted(missing))}")
    return problems


def _subject(example: Example) -> tuple:
    """What must stay in one split: the program's behaviour, or the impossible request."""
    try:
        program = parse_program(example.program)
    except ProgramError as error:
        raise ValueError(f"has an invalid program: {error}") from error
    if program == IMPOSSIBLE:
        if not example.request:
            raise ValueError("is IMPOSSIBLE but names no request")
        return ("request", example.request.strip().lower())
    behaviour = behaviour_of(program)
    if behaviour is None:
        raise ValueError("has a program that never ends")
    return ("behaviour", tuple(behaviour))

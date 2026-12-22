"""Check the generated datasets before anything is trained or tested on them."""

from dataclasses import dataclass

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
    raise NotImplementedError


def check_examples(splits: dict[str, list[Example]]) -> list[str]:
    """Return one message for every bad, repeated or leaked example. Empty means clean."""
    raise NotImplementedError

"""Turn a model's answers on one split into the numbers we report."""

import re
from dataclasses import dataclass

from tell_the_robot.scorer import score

# A code fence (with an optional language name) wrapped around the whole answer.
_FENCED = re.compile(r"\s*```[\w-]*\n(?P<inside>(?:(?!```).)*)```\s*", re.DOTALL)


@dataclass(frozen=True)
class Answer:
    instruction: str
    expected: str
    answer: str  # exactly what the model wrote
    seconds: float  # inference time for this input


@dataclass(frozen=True)
class Summary:
    count: int
    correct: int
    score: float  # fraction correct, 0 to 1
    average_seconds: float
    failed: list[Answer]  # in the order they were run


def summarize(answers: list[Answer]) -> Summary:
    """Score every answer with the scorer and total the results."""
    if not answers:
        raise ValueError("there are no answers to summarize")
    failed = [a for a in answers if not score(a.expected, _unfenced(a.answer)).correct]
    correct = len(answers) - len(failed)
    return Summary(count=len(answers), correct=correct, score=correct / len(answers),
                   average_seconds=sum(a.seconds for a in answers) / len(answers), failed=failed)


def _unfenced(text: str) -> str:
    """Packaging is not the answer: the same rule applies to the original and tuned model."""
    fenced = _FENCED.fullmatch(text)
    return fenced["inside"] if fenced else text

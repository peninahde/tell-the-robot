"""Turn a model's answers on one split into the numbers we report."""

from dataclasses import dataclass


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
    raise NotImplementedError

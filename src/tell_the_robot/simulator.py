"""Run a parsed robot program on a grid and record where the robot went."""

from dataclasses import dataclass

STEP_LIMIT = 500


@dataclass(frozen=True)
class Grid:
    """A grid and the robot's starting state. Squares are (column, row), with (0, 0) top left."""

    start: tuple[int, int]
    facing: str  # "N", "E", "S" or "W"
    blocked: frozenset = frozenset()
    width: int = 8
    height: int = 8


@dataclass(frozen=True)
class RunResult:
    path: tuple  # every square the robot was on, in order, starting with the start square
    facing: str
    finished: bool  # False when the step limit stopped the program


def run_program(program: tuple, grid: Grid) -> RunResult:
    """Run the commands from parse_program. Every command and loop round counts as one step."""
    raise NotImplementedError

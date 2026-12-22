"""Decide whether the model's program does the same thing as the expected one."""

from dataclasses import dataclass

from tell_the_robot.parser import IMPOSSIBLE, ProgramError, parse_program
from tell_the_robot.simulator import Grid, run_program

# Hand-made 8x8 grids. A program must behave like the expected one on every one of them.
TEST_GRIDS = (
    # open space around the start
    Grid(start=(3, 3), facing="N"),
    # a wall straight ahead at the start
    Grid(start=(1, 6), facing="N", blocked=frozenset({(1, 5), (4, 2), (6, 6)})),
    # a wall on the left at the start
    Grid(start=(5, 5), facing="E", blocked=frozenset({(5, 4), (7, 5), (2, 2)})),
    # a wall on the right at the start
    Grid(start=(2, 1), facing="S", blocked=frozenset({(1, 1), (2, 5), (6, 3)})),
    # a wall a few squares ahead
    Grid(start=(6, 4), facing="W", blocked=frozenset({(3, 4), (6, 1), (1, 6)})),
)


class ExpectedProgramError(ValueError):
    """The expected program is broken or never ends, so the dataset needs fixing."""


@dataclass(frozen=True)
class Score:
    correct: bool
    valid: bool  # whether the model's answer is a readable program or IMPOSSIBLE


def score(expected: str, predicted: str) -> Score:
    """Score one model answer against the expected program."""
    wanted = _expected_behaviour(expected)
    try:
        program = parse_program(predicted)
    except ProgramError:
        return Score(correct=False, valid=False)
    return Score(correct=behaviour_of(program) == wanted, valid=True)


def behaviour_of(program: "tuple | str") -> "list | str | None":
    """What the program does on each test grid. None if it never ends on one of them."""
    if program == IMPOSSIBLE:
        return IMPOSSIBLE
    runs = [run_program(program, grid) for grid in TEST_GRIDS]
    if not all(run.finished for run in runs):
        return None
    return [(run.path, run.facing) for run in runs]


def _expected_behaviour(expected: str) -> "list | str":
    try:
        behaviour = behaviour_of(parse_program(expected))
    except ProgramError as error:
        raise ExpectedProgramError(f"expected program {expected!r} is invalid: {error}") from error
    if behaviour is None:
        raise ExpectedProgramError(f"expected program {expected!r} never ends")
    return behaviour

"""Turn the text of a robot program into a structure the simulator can run."""

from dataclasses import dataclass

IMPOSSIBLE = "IMPOSSIBLE"
MAX_NESTING = 10


class ProgramError(ValueError):
    """The text is not a valid robot program. The message says what is wrong."""


@dataclass(frozen=True)
class Not:
    condition: "str | Not"


@dataclass(frozen=True)
class Repeat:
    times: int
    body: tuple


@dataclass(frozen=True)
class Until:
    condition: "str | Not"
    body: tuple


@dataclass(frozen=True)
class If:
    condition: "str | Not"
    body: tuple
    otherwise: tuple = ()


def parse_program(text: str) -> "tuple | str":
    """Return the program's commands as a tuple, or IMPOSSIBLE. Raise ProgramError if invalid."""
    raise NotImplementedError

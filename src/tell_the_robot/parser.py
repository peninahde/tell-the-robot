"""Turn the text of a robot program into a structure the simulator can run."""

import re
from dataclasses import dataclass

IMPOSSIBLE = "IMPOSSIBLE"
MAX_NESTING = 10

_SIMPLE_COMMANDS = ("MOVE", "BACK", "LEFT", "RIGHT")
_WALL_CONDITIONS = ("WALL_AHEAD", "WALL_LEFT", "WALL_RIGHT")
_MIN_REPEAT, _MAX_REPEAT = 2, 20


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
    words = re.findall(r"[{}]|[^\s{}]+", text)
    if words == [IMPOSSIBLE]:
        return IMPOSSIBLE
    if not words:
        raise ProgramError("the program is empty")
    return _Parser(words).commands(depth=0)


class _Parser:
    """Reads the words from left to right, calling itself for each nested block."""

    def __init__(self, words: list[str]) -> None:
        self._words = words
        self._position = 0

    def commands(self, depth: int) -> tuple:
        """Read commands up to the end of the text, or up to the "}" that closes this block."""
        found = []
        while self._peek() is not None and not (depth and self._peek() == "}"):
            found.append(self._command(depth))
        return tuple(found)

    def _command(self, depth: int):
        word = self._take("a command")
        if word in _SIMPLE_COMMANDS:
            return word
        if word == "REPEAT":
            return Repeat(self._repeat_count(), self._block(depth))
        if word == "UNTIL":
            return Until(self._condition(), self._block(depth))
        if word == "IF":
            condition, body = self._condition(), self._block(depth)
            if self._peek() != "ELSE":
                return If(condition, body)
            self._take("ELSE")
            return If(condition, body, self._block(depth))
        raise ProgramError(f"expected a command, found {word!r}")

    def _block(self, depth: int) -> tuple:
        if depth >= MAX_NESTING:
            raise ProgramError(f"blocks are nested more than {MAX_NESTING} deep")
        self._expect("{")
        body = self.commands(depth + 1)
        if not body:
            raise ProgramError("a block is empty")
        self._expect("}")
        return body

    def _condition(self, depth: int = 0) -> "str | Not":
        word = self._take("a condition")
        if word == "NOT":
            if depth >= MAX_NESTING:
                raise ProgramError(f"NOT is repeated more than {MAX_NESTING} times")
            return Not(self._condition(depth + 1))
        if word in _WALL_CONDITIONS:
            return word
        raise ProgramError(f"expected a condition, found {word!r}")

    def _repeat_count(self) -> int:
        word = self._take("a repeat count")
        if re.fullmatch(r"[0-9]+", word) and _MIN_REPEAT <= int(word) <= _MAX_REPEAT:
            return int(word)
        raise ProgramError(f"repeat count must be {_MIN_REPEAT} to {_MAX_REPEAT}, found {word!r}")

    def _expect(self, wanted: str) -> None:
        word = self._take(repr(wanted))
        if word != wanted:
            raise ProgramError(f"expected {wanted!r}, found {word!r}")

    def _peek(self) -> str | None:
        return self._words[self._position] if self._position < len(self._words) else None

    def _take(self, wanted: str) -> str:
        word = self._peek()
        if word is None:
            raise ProgramError(f"the program ended where {wanted} was expected")
        self._position += 1
        return word

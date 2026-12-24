"""Say in plain English what a robot program does."""

from itertools import groupby

from tell_the_robot.parser import IMPOSSIBLE, If, Not, Repeat, Until

_WALLS = {"WALL_AHEAD": "ahead", "WALL_LEFT": "on the left", "WALL_RIGHT": "on the right"}


def describe(program: "tuple | str") -> str:
    """One sentence for a program from parse_program."""
    if program == IMPOSSIBLE:
        return "The robot cannot do what was asked."
    text = _steps(program)
    return text[0].upper() + text[1:] + "."


def _steps(commands: tuple) -> str:
    parts = []
    for command, same in groupby(commands):
        times = len(list(same))
        if isinstance(command, str):
            parts.append(_simple(command, times))
        else:
            parts += [_block(command)] * times
    return ", then ".join(parts)


def _simple(command: str, times: int) -> str:
    if command in ("MOVE", "BACK"):
        way = "forward" if command == "MOVE" else "backward"
        return f"move {way} {'one square' if times == 1 else f'{times} squares'}"
    turn = f"turn {command.lower()}"
    return {1: turn, 2: f"{turn} twice"}.get(times, f"{turn} {times} times")


def _block(command) -> str:
    match command:
        case Repeat(times, (("MOVE" | "BACK") as only,)):
            return _simple(only, times)
        case Repeat(times, body):
            return f"repeat {times} times ({_steps(body)})"
        case Until(condition, body):
            simple = {("MOVE",): "move forward", ("BACK",): "move backward"}.get(body)
            if simple:
                return f"{simple} until {_condition(condition)}"
            return f"keep doing this until {_condition(condition)}: ({_steps(body)})"
        case If(condition, body, otherwise):
            text = f"if {_condition(condition)}, ({_steps(body)})"
            return f"{text}, otherwise ({_steps(otherwise)})" if otherwise else text


def _condition(condition) -> str:
    wanted = True
    while isinstance(condition, Not):
        condition, wanted = condition.condition, not wanted
    return f"there is {'a' if wanted else 'no'} wall {_WALLS[condition]}"

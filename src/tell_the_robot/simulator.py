"""Run a parsed robot program on a grid and record where the robot went."""

from dataclasses import dataclass

from tell_the_robot.parser import If, Not, Repeat, Until

STEP_LIMIT = 500

_DIRECTIONS = ("N", "E", "S", "W")  # clockwise, so turning right is one place further on
_OFFSETS = {"N": (0, -1), "E": (1, 0), "S": (0, 1), "W": (-1, 0)}
# Quarter turns clockwise from the way the robot faces
_AHEAD, _RIGHT, _BEHIND, _LEFT = 0, 1, 2, 3
_WALL_SIDES = {"WALL_AHEAD": _AHEAD, "WALL_RIGHT": _RIGHT, "WALL_LEFT": _LEFT}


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
    states: tuple = ()  # (square, facing) at the start and after each move or turn, for drawing


def run_program(program: tuple, grid: Grid) -> RunResult:
    """Run the commands from parse_program. Every command and loop round counts as one step."""
    robot = _Robot(grid)
    try:
        robot.run(program)
        finished = True
    except _StepLimitReached:
        finished = False
    return RunResult(tuple(robot.path), robot.facing, finished, tuple(robot.states))


class _StepLimitReached(Exception):
    pass


class _Robot:
    def __init__(self, grid: Grid) -> None:
        self._grid = grid
        self._steps = 0
        self.facing = grid.facing
        self.path = [grid.start]
        self.states = [(grid.start, grid.facing)]

    def run(self, commands: tuple) -> None:
        for command in commands:
            self._run_command(command)

    def _run_command(self, command) -> None:
        match command:
            case "MOVE":
                self._count_step()
                self._go(_AHEAD)
            case "BACK":
                self._count_step()
                self._go(_BEHIND)
            case "LEFT":
                self._count_step()
                self.facing = self._direction(_LEFT)
                self._record()
            case "RIGHT":
                self._count_step()
                self.facing = self._direction(_RIGHT)
                self._record()
            case Repeat(times, body):
                for _ in range(times):
                    self._count_step()
                    self.run(body)
            case Until(condition, body):
                while not self._is_true(condition):
                    self._count_step()
                    self.run(body)
            case If(condition, body, otherwise):
                self.run(body if self._is_true(condition) else otherwise)

    def _record(self) -> None:
        self.states.append((self.path[-1], self.facing))

    def _count_step(self) -> None:
        if self._steps >= STEP_LIMIT:
            raise _StepLimitReached
        self._steps += 1

    def _direction(self, quarter_turns: int) -> str:
        return _DIRECTIONS[(_DIRECTIONS.index(self.facing) + quarter_turns) % 4]

    def _neighbour(self, side: int) -> tuple[int, int]:
        column, row = self.path[-1]
        column_offset, row_offset = _OFFSETS[self._direction(side)]
        return column + column_offset, row + row_offset

    def _is_wall(self, square: tuple[int, int]) -> bool:
        column, row = square
        inside = 0 <= column < self._grid.width and 0 <= row < self._grid.height
        return not inside or square in self._grid.blocked

    def _go(self, side: int) -> None:
        square = self._neighbour(side)
        if not self._is_wall(square):
            self.path.append(square)
            self._record()

    def _is_true(self, condition) -> bool:
        if isinstance(condition, Not):
            return not self._is_true(condition.condition)
        return self._is_wall(self._neighbour(_WALL_SIDES[condition]))

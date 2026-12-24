import pytest

from tell_the_robot.describe import describe
from tell_the_robot.parser import parse_program


@pytest.mark.parametrize("program, sentence", [
    ("MOVE MOVE MOVE LEFT LEFT", "Move forward 3 squares, then turn left twice."),
    ("UNTIL WALL_AHEAD { MOVE } RIGHT",
     "Move forward until there is a wall ahead, then turn right."),
    ("REPEAT 4 { MOVE RIGHT }", "Repeat 4 times (move forward one square, then turn right)."),
    ("IF NOT WALL_LEFT { LEFT } ELSE { BACK }",
     "If there is no wall on the left, (turn left), otherwise (move backward one square)."),
    ("REPEAT 3 { MOVE }", "Move forward 3 squares."),
    ("IMPOSSIBLE", "The robot cannot do what was asked."),
])
def test_each_kind_of_program_reads_as_plain_english(program, sentence):
    assert describe(parse_program(program)) == sentence

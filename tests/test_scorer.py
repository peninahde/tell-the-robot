import pytest

from tell_the_robot.scorer import TEST_GRIDS, ExpectedProgramError, Score, score

CORRECT = Score(correct=True, valid=True)
WRONG = Score(correct=False, valid=True)
INVALID = Score(correct=False, valid=False)


@pytest.mark.parametrize(
    "expected, predicted",
    [
        ("MOVE MOVE RIGHT", "MOVE MOVE RIGHT"),
        ("RIGHT", "LEFT LEFT LEFT"),
        ("LEFT LEFT", "RIGHT RIGHT"),
        ("REPEAT 3 { BACK }", "BACK BACK BACK"),
    ],
)
def test_a_program_that_behaves_the_same_is_correct(expected, predicted):
    assert score(expected, predicted) == CORRECT


@pytest.mark.parametrize(
    "expected, predicted",
    [
        ("MOVE", "BACK"),
        ("MOVE", "MOVE LEFT"),  # same path, different final facing
        ("MOVE RIGHT MOVE", "RIGHT MOVE LEFT MOVE RIGHT"),  # same end, different route
        ("UNTIL WALL_AHEAD { MOVE }", "MOVE MOVE"),
    ],
)
def test_a_program_that_behaves_differently_on_some_grid_is_wrong(expected, predicted):
    assert score(expected, predicted) == WRONG


@pytest.mark.parametrize("predicted", ["", "Sure! MOVE", "REPEAT 3 { MOVE"])
def test_an_answer_that_is_not_a_program_is_wrong_and_invalid(predicted):
    assert score("MOVE", predicted) == INVALID


def test_an_answer_that_never_ends_is_wrong():
    assert score("LEFT", "UNTIL WALL_AHEAD { LEFT RIGHT }") == WRONG


@pytest.mark.parametrize(
    "expected, predicted, result",
    [
        ("IMPOSSIBLE", "IMPOSSIBLE", CORRECT),
        ("IMPOSSIBLE", "MOVE", WRONG),
        ("MOVE", "IMPOSSIBLE", WRONG),
    ],
)
def test_impossible_is_correct_only_when_it_is_the_expected_answer(expected, predicted, result):
    assert score(expected, predicted) == result


@pytest.mark.parametrize("expected", ["JUMP", "UNTIL WALL_AHEAD { LEFT RIGHT }"])
def test_a_broken_or_endless_expected_program_is_reported_as_a_data_error(expected):
    with pytest.raises(ExpectedProgramError):
        score(expected, "MOVE")


@pytest.mark.parametrize("condition", ["WALL_AHEAD", "WALL_LEFT", "WALL_RIGHT"])
def test_the_grids_punish_ignoring_a_wall_condition(condition):
    expected = f"IF {condition} {{ LEFT }}"
    assert score(expected, "LEFT") == WRONG  # as if the wall were always there
    assert score(expected, "LEFT RIGHT") == WRONG  # as if the wall were never there


def test_no_grid_starts_the_robot_on_a_blocked_square():
    assert len(TEST_GRIDS) == 5
    assert all(grid.start not in grid.blocked for grid in TEST_GRIDS)

import pytest

from tell_the_robot.parser import parse_program
from tell_the_robot.simulator import STEP_LIMIT, Grid, run_program

MIDDLE = Grid(start=(3, 3), facing="N")
AT_TOP_EDGE = Grid(start=(3, 0), facing="N")


def run(text, grid=MIDDLE):
    return run_program(parse_program(text), grid)


def test_move_goes_forward_and_the_path_records_every_square():
    result = run("MOVE MOVE")
    assert result.path == ((3, 3), (3, 2), (3, 1))
    assert result.facing == "N"
    assert result.finished


def test_back_moves_backward_without_turning():
    result = run("BACK")
    assert result.path == ((3, 3), (3, 4))
    assert result.facing == "N"


@pytest.mark.parametrize(
    "text, square, facing",
    [("RIGHT MOVE", (4, 3), "E"), ("LEFT MOVE", (2, 3), "W"), ("LEFT LEFT MOVE", (3, 4), "S")],
)
def test_turns_change_the_direction_of_travel(text, square, facing):
    result = run(text)
    assert result.path == ((3, 3), square)
    assert result.facing == facing


def test_moving_off_the_grid_does_nothing_and_the_program_carries_on():
    result = run("MOVE RIGHT MOVE", Grid(start=(0, 0), facing="N"))
    assert result.path == ((0, 0), (1, 0))
    assert result.finished


@pytest.mark.parametrize("text, blocked", [("MOVE", (3, 2)), ("BACK", (3, 4))])
def test_a_blocked_square_stops_the_robot(text, blocked):
    result = run(text, Grid(start=(3, 3), facing="N", blocked=frozenset({blocked})))
    assert result.path == ((3, 3),)


def test_nested_repeats_walk_a_square_and_return_to_the_start():
    result = run("REPEAT 4 { REPEAT 2 { MOVE } RIGHT }")
    assert result.path == (
        (3, 3), (3, 2), (3, 1), (4, 1), (5, 1), (5, 2), (5, 3), (4, 3), (3, 3),
    )
    assert result.facing == "N"


def test_until_walks_up_to_the_edge_of_the_grid():
    assert run("UNTIL WALL_AHEAD { MOVE }").path[-1] == (3, 0)


def test_until_stops_in_front_of_a_blocked_square():
    grid = Grid(start=(3, 3), facing="N", blocked=frozenset({(3, 0)}))
    assert run("UNTIL WALL_AHEAD { MOVE }", grid).path[-1] == (3, 1)


def test_until_does_not_run_at_all_when_its_condition_is_already_true():
    result = run("UNTIL WALL_AHEAD { BACK }", AT_TOP_EDGE)
    assert result.path == ((3, 0),)
    assert result.finished


@pytest.mark.parametrize("grid, square", [(AT_TOP_EDGE, (4, 0)), (MIDDLE, (3, 2))])
def test_if_else_picks_the_block_that_matches_the_wall(grid, square):
    result = run("IF WALL_AHEAD { RIGHT MOVE } ELSE { MOVE }", grid)
    assert result.path[-1] == square


@pytest.mark.parametrize("condition, facing", [("WALL_LEFT", "E"), ("WALL_RIGHT", "W")])
def test_left_and_right_walls_are_relative_to_the_way_the_robot_faces(condition, facing):
    # In both cases the only wall beside the robot is the top edge of the grid.
    result = run(f"IF {condition} {{ MOVE }}", Grid(start=(3, 0), facing=facing))
    assert len(result.path) == 2


def test_not_lets_the_robot_walk_until_an_opening_appears_on_its_right():
    grid = Grid(start=(3, 4), facing="N", blocked=frozenset({(4, 4), (4, 3)}))
    result = run("UNTIL NOT WALL_RIGHT { MOVE } RIGHT MOVE", grid)
    assert result.path == ((3, 4), (3, 3), (3, 2), (4, 2))
    assert result.facing == "E"


@pytest.mark.parametrize(
    "text",
    [
        "UNTIL WALL_AHEAD { LEFT RIGHT }",
        "UNTIL WALL_AHEAD { IF WALL_AHEAD { MOVE } }",  # the loop runs no command at all
    ],
)
def test_a_program_that_never_ends_is_stopped_and_marked_unfinished(text):
    assert not run(text).finished


@pytest.mark.parametrize("steps, finished", [(STEP_LIMIT, True), (STEP_LIMIT + 1, False)])
def test_a_program_may_use_exactly_the_step_limit_but_no_more(steps, finished):
    assert run_program(("LEFT",) * steps, MIDDLE).finished is finished


def test_every_step_records_where_the_robot_is_and_which_way_it_faces():
    result = run("MOVE RIGHT MOVE")
    assert result.states == (((3, 3), "N"), ((3, 2), "N"), ((3, 2), "E"), ((4, 2), "E"))

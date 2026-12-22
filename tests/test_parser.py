import pytest

from tell_the_robot.parser import IMPOSSIBLE, If, Not, ProgramError, Repeat, Until, parse_program


def test_simple_commands_are_read_in_order():
    assert parse_program("MOVE BACK LEFT RIGHT") == ("MOVE", "BACK", "LEFT", "RIGHT")


def test_repeat_holds_its_count_and_block():
    assert parse_program("REPEAT 3 { MOVE LEFT }") == (Repeat(3, ("MOVE", "LEFT")),)


def test_until_holds_its_condition_and_block():
    assert parse_program("UNTIL WALL_AHEAD { MOVE }") == (Until("WALL_AHEAD", ("MOVE",)),)


def test_if_may_come_with_or_without_else():
    assert parse_program("IF WALL_LEFT { RIGHT }") == (If("WALL_LEFT", ("RIGHT",)),)
    assert parse_program("IF WALL_AHEAD { LEFT } ELSE { MOVE }") == (
        If("WALL_AHEAD", ("LEFT",), ("MOVE",)),
    )


def test_not_reverses_a_condition():
    assert parse_program("UNTIL NOT WALL_RIGHT { MOVE }") == (Until(Not("WALL_RIGHT"), ("MOVE",)),)


def test_blocks_can_be_nested_and_followed_by_more_commands():
    assert parse_program("REPEAT 4 { REPEAT 2 { MOVE } RIGHT } BACK") == (
        Repeat(4, (Repeat(2, ("MOVE",)), "RIGHT")),
        "BACK",
    )


def test_line_breaks_and_tight_braces_are_accepted():
    assert parse_program("  REPEAT 2{MOVE\n  LEFT}\n") == (Repeat(2, ("MOVE", "LEFT")),)


def test_impossible_on_its_own_is_recognised():
    assert parse_program("IMPOSSIBLE") == IMPOSSIBLE


@pytest.mark.parametrize("count", ["2", "20"])
def test_repeat_accepts_the_smallest_and_largest_counts(count):
    assert parse_program(f"REPEAT {count} {{ MOVE }}") == (Repeat(int(count), ("MOVE",)),)


@pytest.mark.parametrize("count", ["1", "21", "0", "-3", "2.5", "three", ""])
def test_repeat_rejects_counts_outside_two_to_twenty(count):
    with pytest.raises(ProgramError):
        parse_program(f"REPEAT {count} {{ MOVE }}")


@pytest.mark.parametrize(
    "text",
    [
        "",
        "JUMP",
        "move",
        "MOVE.",
        "Sure! MOVE",
        "REPEAT 3 MOVE",
        "REPEAT 3 { }",
        "REPEAT 3 { MOVE",
        "MOVE }",
        "UNTIL { MOVE }",
        "IF DOOR_AHEAD { MOVE }",
        "ELSE { MOVE }",
        "IF WALL_AHEAD { LEFT } ELSE { }",
        "MOVE IMPOSSIBLE",
        "REPEAT 2 { IMPOSSIBLE }",
    ],
)
def test_text_that_breaks_the_language_rules_is_rejected(text):
    with pytest.raises(ProgramError):
        parse_program(text)


def test_error_message_names_the_unknown_word():
    with pytest.raises(ProgramError, match="JUMP"):
        parse_program("MOVE JUMP")


def test_absurdly_deep_nesting_is_an_invalid_program_not_a_crash():
    text = "REPEAT 2 { " * 500 + "MOVE" + " }" * 500
    with pytest.raises(ProgramError):
        parse_program(text)


def test_endlessly_repeated_not_is_an_invalid_program_not_a_crash():
    with pytest.raises(ProgramError):
        parse_program("UNTIL " + "NOT " * 5000 + "WALL_AHEAD { MOVE }")

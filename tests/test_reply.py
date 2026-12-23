from tell_the_robot.reply import is_complete, program_line


def test_the_program_is_the_first_line_that_is_not_blank_or_a_code_fence():
    assert program_line("\n```python\nMOVE LEFT\n```\nWait, let me check") == "MOVE LEFT"
    assert program_line("```\n") == ""


def test_generation_stops_only_after_the_program_line_has_ended():
    assert not is_complete("MOVE LE")
    assert not is_complete("```python\nMOVE")
    assert is_complete("MOVE LEFT\n")

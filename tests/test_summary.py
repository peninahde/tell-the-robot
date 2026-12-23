import pytest

from tell_the_robot.scorer import ExpectedProgramError
from tell_the_robot.summary import Answer, summarize


def answer(expected, got, seconds=1.0, instruction="do it"):
    return Answer(instruction, expected, got, seconds)


def test_summary_counts_correct_answers_and_gives_the_score_as_a_fraction():
    summary = summarize([answer("LEFT", "LEFT"), answer("BACK", "BACK"),
                         answer("MOVE", "MOVE"), answer("RIGHT", "LEFT")])
    assert (summary.count, summary.correct, summary.score) == (4, 3, 0.75)


def test_an_answer_that_behaves_the_same_but_is_written_differently_counts_as_correct():
    summary = summarize([answer("MOVE MOVE", "REPEAT 2 { MOVE }")])
    assert summary.correct == 1 and summary.failed == []


def test_wrong_and_unreadable_answers_are_listed_as_failed_in_the_order_they_ran():
    wrong = answer("LEFT", "RIGHT", instruction="turn left")
    chatter = answer("MOVE", "Sure! MOVE", instruction="step")
    summary = summarize([wrong, answer("BACK", "BACK"), chatter])
    assert summary.failed == [wrong, chatter]


def test_average_time_is_taken_over_all_answers_right_or_wrong():
    summary = summarize([answer("LEFT", "LEFT", seconds=1.0), answer("LEFT", "RIGHT", seconds=4.0)])
    assert summary.average_seconds == pytest.approx(2.5)


def test_a_broken_expected_program_stops_the_summary_instead_of_counting_against_the_model():
    with pytest.raises(ExpectedProgramError):
        summarize([answer("JUMP", "MOVE")])


def test_a_code_fence_around_the_whole_answer_is_ignored_but_extra_talk_still_fails():
    fenced = answer("LEFT", "```python\nLEFT\n```")
    chatty = answer("LEFT", "```\nLEFT\n```\nHope that helps!")
    summary = summarize([fenced, chatty])
    assert summary.correct == 1 and summary.failed == [chatty]


def test_summarizing_no_answers_is_an_error_rather_than_a_score_of_zero():
    with pytest.raises(ValueError, match="no answers"):
        summarize([])

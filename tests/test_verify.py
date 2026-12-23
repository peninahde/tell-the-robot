import json

from tell_the_robot.verify import check_labels


def checker_answering(programs):
    """A fake checker that gives these programs for instructions 1, 2, 3, ..."""
    answers = [{"number": i, "program": p} for i, p in enumerate(programs, 1)]
    return lambda messages: {"choices": [{"message": {"content": json.dumps({"answers": answers})}}],
                             "usage": {"cost": 0.001}}


def examples(*programs):
    return [{"instruction": f"instruction {i}", "program": p, "category": "simple"}
            for i, p in enumerate(programs)]


def test_only_answers_that_behave_differently_or_are_missing_get_flagged():
    data = examples("MOVE MOVE", "LEFT", "BACK", "RIGHT")
    # same behaviour written differently, a real disagreement, a broken program, no answer
    flagged, cost = check_labels(data, checker_answering(["REPEAT 2 { MOVE }", "RIGHT", "JUMP"]))
    assert [item["index"] for item in flagged] == [1, 2, 3]
    assert cost == 0.001


def test_checking_never_changes_the_data():
    data = examples("LEFT")
    check_labels(data, checker_answering(["RIGHT"]))
    assert data == examples("LEFT")

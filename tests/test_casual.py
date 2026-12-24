import json

from tell_the_robot import casual
from tell_the_robot.data_checks import CATEGORIES, Example

# Seven programs of each kind that all behave differently
ENDINGS = ("MOVE", "BACK", "LEFT", "RIGHT", "MOVE LEFT", "MOVE RIGHT", "BACK LEFT")
BEFORE = {
    "simple": "",
    "repeat": "REPEAT 2 { MOVE RIGHT } ",
    "until": "UNTIL WALL_AHEAD { MOVE } ",
    "if": "IF WALL_AHEAD { LEFT } ",
    "combined": "REPEAT 2 { IF WALL_AHEAD { LEFT } MOVE } ",
}


def test_an_example_that_behaves_like_an_existing_one_is_never_kept():
    def ask(messages):
        category = next(c for c in CATEGORIES if messages[1]["content"].find(casual.g.CATEGORY_BRIEFS[c]) >= 0)
        items = [{"instruction": f"{category} {n}", "program": "IMPOSSIBLE" if category == "impossible" else BEFORE[category] + ENDINGS[n - 1],
                  "request": f"thing {n}"} for n in range(1, 8)]
        return {"choices": [{"message": {"content": json.dumps({"examples": items})}}]}

    existing = [Example("go one", "MOVE", "simple"), Example("jump", "IMPOSSIBLE", "impossible", "thing 1")]
    results, _ = casual.collect(ask, ["test"], existing)

    programs = [e.program for e in results["test"]]
    assert "MOVE" not in programs
    assert "thing 1" not in [e.request for e in results["test"]]
    assert len(results["test"]) == 30


def test_training_may_reword_a_training_behaviour_but_not_repeat_its_wording():
    def ask(messages):
        category = next(c for c in CATEGORIES if casual.g.CATEGORY_BRIEFS[c] in messages[1]["content"])
        items = [{"instruction": f"{category} {n}",
                  "program": "IMPOSSIBLE" if category == "impossible" else BEFORE[category] + ENDINGS[n - 1],
                  "request": f"thing {n}"} for n in range(1, 8)] * 2
        items += [{"instruction": f"{category} extra {n}",
                   "program": "IMPOSSIBLE" if category == "impossible" else BEFORE[category] + "BACK " * (n + 1),
                   "request": f"other {n}"} for n in range(1, 8)]
        return {"choices": [{"message": {"content": json.dumps({"examples": items})}}]}

    trained = [Example("simple 1", "MOVE", "simple")]
    results, _ = casual.collect(ask, ["train"], existing=[], same_split=trained)

    simple = {e.instruction: e.program for e in results["train"] if e.category == "simple"}
    assert "simple 1" not in simple
    assert len(results["train"]) == 60

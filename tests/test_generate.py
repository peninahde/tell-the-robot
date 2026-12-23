import itertools
import json

import pytest

from tell_the_robot import generate
from tell_the_robot.data_checks import CATEGORIES, check_examples, check_sizes

TURNS = ["", "LEFT", "RIGHT", "LEFT LEFT", "BACK", "MOVE", "MOVE MOVE", "RIGHT MOVE"]


def programs(category):
    """Many different valid programs of one category."""
    cores = {
        "simple": ["MOVE", "BACK", "MOVE MOVE", "BACK BACK", "MOVE BACK MOVE"],
        "repeat": [f"REPEAT {n} {{ MOVE }}" for n in range(2, 7)],
        "until": [f"UNTIL WALL_AHEAD {{ {body} }}" for body in
                  ("MOVE", "MOVE MOVE", "MOVE RIGHT MOVE LEFT")],
        "if": [f"IF {c} {{ MOVE LEFT }}" for c in ("WALL_AHEAD", "WALL_LEFT", "WALL_RIGHT",
                                                   "NOT WALL_AHEAD", "NOT WALL_LEFT")],
        "combined": [f"REPEAT {n} {{ IF WALL_AHEAD {{ LEFT }} ELSE {{ MOVE }} }}" for n in range(2, 7)],
    }[category]
    for before, core, after in itertools.product(TURNS, cores, TURNS):
        yield " ".join(f"{before} {core} {after}".split())


class FakeModel:
    """Stands in for the API: answers each request with fresh examples of the asked category."""

    def __init__(self, extra=()):
        self.extra = list(extra)
        self.calls = 0
        self.numbers = itertools.count()
        self.pools = {c: programs(c) for c in CATEGORIES if c != "impossible"}

    def __call__(self, messages):
        self.calls += 1
        asked = messages[1]["content"]
        category = next(c for c, brief in generate.CATEGORY_BRIEFS.items() if brief in asked)
        items = list(self.extra)
        for _ in range(generate.BATCH_SIZE):
            number = next(self.numbers)
            program = "IMPOSSIBLE" if category == "impossible" else next(self.pools[category])
            request = f"request {number}" if category == "impossible" else ""
            items.append({"instruction": f"instruction {number}", "program": program, "request": request})
        return {"choices": [{"message": {"content": json.dumps({"examples": items})}}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 20, "cost": 0.001}}


def test_generated_splits_have_the_chosen_sizes_and_pass_every_data_check():
    splits, usage = generate.generate(FakeModel())
    assert {name: len(examples) for name, examples in splits.items()} == {
        "train": 240, "validation": 36, "test": 48}
    assert check_sizes(splits) + check_examples(splits) == []
    assert usage["completion_tokens"] == 20 * usage["calls"]


def test_broken_endless_and_wrong_category_programs_are_not_kept():
    bad = ["JUMP", "UNTIL WALL_AHEAD { LEFT RIGHT }", ""]
    extra = [{"instruction": f"bad {i}", "program": p, "request": ""} for i, p in enumerate(bad)]
    splits, _ = generate.generate(FakeModel(extra))
    kept = [example.program for examples in splits.values() for example in examples]
    assert not set(bad) & set(kept)


def test_generation_stops_with_an_error_at_the_call_limit():
    model = FakeModel()
    with pytest.raises(generate.GenerationError, match="call limit of 2"):
        generate.generate(model, max_calls=2)
    assert model.calls == 2


def test_generation_stops_when_the_model_only_repeats_itself():
    reply = FakeModel()([None, {"content": generate.CATEGORY_BRIEFS["simple"]}])
    calls = []
    with pytest.raises(generate.GenerationError, match="added nothing new to simple"):
        generate.generate(lambda messages: calls.append(messages) or reply)
    assert len(calls) == 1 + generate.MAX_STALLED_CALLS


def test_a_dry_run_shows_the_model_and_calls_nothing(monkeypatch, capsys):
    monkeypatch.setattr(generate, "call_openrouter", lambda *args: pytest.fail("called the API"))
    assert generate.main(["--dry-run"]) == 0
    assert generate.MODEL in capsys.readouterr().out

import pytest

from tell_the_robot.data_checks import CATEGORIES, Example, check_examples, check_sizes

PROGRAMS = {
    "train": ["MOVE", "REPEAT 3 { MOVE }", "UNTIL WALL_AHEAD { MOVE }",
              "IF WALL_AHEAD { LEFT } ELSE { MOVE }", "REPEAT 4 { REPEAT 2 { MOVE } RIGHT }", "IMPOSSIBLE"],
    "validation": ["BACK", "REPEAT 3 { BACK }", "UNTIL WALL_AHEAD { MOVE } RIGHT",
                   "IF WALL_LEFT { RIGHT }", "LEFT UNTIL WALL_AHEAD { MOVE }", "IMPOSSIBLE"],
    "test": ["RIGHT", "REPEAT 2 { LEFT MOVE }", "UNTIL WALL_AHEAD { MOVE } LEFT",
             "IF WALL_RIGHT { LEFT }", "UNTIL WALL_AHEAD { MOVE } LEFT LEFT", "IMPOSSIBLE"],
}


def clean_splits():
    """A tiny dataset with nothing wrong: every category in every split."""
    return {
        split: [
            Example(f"{split} {category} instruction", program, category,
                    request=f"{split} request" if program == "IMPOSSIBLE" else "")
            for category, program in zip(CATEGORIES, programs)
        ]
        for split, programs in PROGRAMS.items()
    }


def problems_after_adding(split, example):
    splits = clean_splits()
    splits[split].append(example)
    return check_examples(splits)


def test_a_clean_dataset_has_no_problems():
    assert check_examples(clean_splits()) == []


def test_the_same_wording_twice_is_a_problem_whatever_the_capitals_and_punctuation():
    repeat = Example("  Train SIMPLE, instruction!", "LEFT", "simple")
    [problem] = problems_after_adding("train", repeat)
    assert "repeated instruction" in problem


@pytest.mark.parametrize("program", ["JUMP", "UNTIL WALL_AHEAD { LEFT RIGHT }"])
def test_a_broken_or_endless_program_is_a_problem(program):
    [problem] = problems_after_adding("train", Example("do something odd", program, "simple"))
    assert "do something odd" in problem


def test_an_unknown_category_is_a_problem():
    [problem] = problems_after_adding("train", Example("go on", "MOVE", "movement"))
    assert "movement" in problem


def test_every_split_needs_every_category():
    splits = clean_splits()
    splits["test"] = [example for example in splits["test"] if example.category != "until"]
    [problem] = check_examples(splits)
    assert "test" in problem and "until" in problem


def test_programs_that_behave_the_same_may_not_be_in_two_splits():
    # "RIGHT" is in the test split, and three left turns do exactly the same thing.
    [problem] = problems_after_adding("train", Example("spin round to the right", "LEFT LEFT LEFT", "simple"))
    assert "train" in problem and "test" in problem


def test_programs_that_behave_the_same_may_share_a_split():
    assert problems_after_adding("test", Example("face right", "LEFT LEFT LEFT", "simple")) == []


def test_one_impossible_request_may_not_be_in_two_splits():
    leak = Example("please jump", "IMPOSSIBLE", "impossible", request="train request")
    [problem] = problems_after_adding("test", leak)
    assert "train request" in problem


def test_an_impossible_example_must_name_its_request():
    [problem] = problems_after_adding("train", Example("please sing", "IMPOSSIBLE", "impossible"))
    assert "please sing" in problem


def sized(train, validation, test):
    example = Example("go", "MOVE", "simple")
    return {"train": [example] * train, "validation": [example] * validation, "test": [example] * test}


@pytest.mark.parametrize("sizes", [(100, 20, 30), (300, 40, 50)])
def test_split_sizes_at_the_limits_are_accepted(sizes):
    assert check_sizes(sized(*sizes)) == []


@pytest.mark.parametrize(
    "sizes, split",
    [((99, 20, 30), "train"), ((301, 20, 30), "train"), ((100, 19, 30), "validation"), ((100, 20, 29), "test")],
)
def test_a_split_outside_its_size_limits_is_a_problem(sizes, split):
    [problem] = check_sizes(sized(*sizes))
    assert split in problem


def test_a_missing_split_is_a_problem():
    splits = sized(100, 20, 30)
    del splits["test"]
    [problem] = check_sizes(splits)
    assert "test" in problem

import pytest

from tell_the_robot.data_checks import CATEGORIES
from tell_the_robot.prompts import VARIANTS, build_messages

TRAIN = [{"instruction": f"train {c}", "program": "LEFT", "category": c} for c in CATEGORIES]


@pytest.mark.parametrize("variant", VARIANTS)
def test_every_prompt_ends_with_the_instruction_and_takes_examples_only_from_training(variant):
    messages = build_messages(variant, "spin around", TRAIN)
    assert messages[-1] == {"role": "user", "content": "spin around"}
    text = " ".join(m["content"] for m in messages)
    assert ("train simple" in text) == (variant != "rules")

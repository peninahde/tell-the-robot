import json
from pathlib import Path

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


def test_no_casual_test_or_validation_instruction_is_quoted_in_the_casual_prompt():
    prompt = build_messages("casual_chat_examples", "", TRAIN)[0]["content"]
    for split in ("test", "validation"):
        for row in json.loads(Path(f"data/v2/{split}.json").read_text(encoding="utf-8")):
            assert f'"{row["instruction"]}"' not in prompt and "turn around" not in prompt

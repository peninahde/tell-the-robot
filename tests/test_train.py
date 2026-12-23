from tell_the_robot.data_checks import CATEGORIES
from tell_the_robot.prompts import worked_examples
from tell_the_robot.train import encode, tiny_subset


class FakeTokenizer:
    eos_token = "<end>"

    def apply_chat_template(self, messages, **options):
        return {"input_ids": [1, 2, 3]}

    def __call__(self, text, add_special_tokens):
        return {"input_ids": [ord(c) for c in text]}


def test_only_the_program_and_the_end_token_are_learned():
    ids, labels = encode(FakeTokenizer(), [], "GO")
    end = [ord(c) for c in "GO<end>"]
    assert ids == [1, 2, 3, *end]
    assert labels == [-100, -100, -100, *end]


def test_the_tiny_set_covers_every_category_without_the_examples_shown_in_the_prompt():
    train = [{"instruction": f"{c} {i}", "program": "LEFT", "category": c}
             for c in CATEGORIES for i in range(4)]
    tiny = tiny_subset(train)
    assert {e["category"] for e in tiny} == set(CATEGORIES)
    assert not [e for e in tiny if e in worked_examples(train)]

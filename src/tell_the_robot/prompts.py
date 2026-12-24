"""The prompts the original model is tried with. Worked examples come from training data only."""

from tell_the_robot.casual import CASUAL_RULES
from tell_the_robot.data_checks import CATEGORIES
from tell_the_robot.verify import CHECKER_PROMPT

RULES = CHECKER_PROMPT.replace("Answer every numbered instruction with its number and one program.",
                               "Reply with the program only, on one line, with no explanation.")

# The casual meanings without "turn around", which is itself an item in the casual test set
CASUAL_MEANINGS = "\n".join(line for line in CASUAL_RULES.splitlines() if "turn around" not in line)

VARIANTS = ("rules", "rules_examples", "rules_chat_examples", "casual_chat_examples")


def worked_examples(train: list[dict]) -> list[dict]:
    """The first training example of each category."""
    return [next(e for e in train if e["category"] == category) for category in CATEGORIES]


def build_messages(variant: str, instruction: str, train: list[dict]) -> list[dict]:
    if variant not in VARIANTS:
        raise ValueError(f"unknown prompt {variant!r}; choose one of {', '.join(VARIANTS)}")
    system, turns = RULES, []
    if variant == "rules_examples":
        system += "\n\nExamples:\n" + "\n".join(
            f"Instruction: {e['instruction']}\nProgram: {e['program']}" for e in worked_examples(train))
    if variant == "casual_chat_examples":
        system += "\n\n" + CASUAL_MEANINGS
    if variant.endswith("chat_examples"):
        for example in worked_examples(train):
            turns += [{"role": "user", "content": example["instruction"]},
                      {"role": "assistant", "content": example["program"]}]
    return [{"role": "system", "content": system}, *turns, {"role": "user", "content": instruction}]

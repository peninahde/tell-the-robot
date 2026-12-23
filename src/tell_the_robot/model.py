"""Load the pinned base model and ask it for one program."""

import time

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, StoppingCriteriaList

from tell_the_robot.reply import is_complete

MODEL_ID = "LiquidAI/LFM3-1.7B"
REVISION = "f72dfe953f534820b0cbbbff63b003fd2d43ced5"
# The model ships with a repetition penalty of 1.1, which works against programs like MOVE MOVE.
DECODING = {"do_sample": False, "max_new_tokens": 150, "repetition_penalty": 1.0}


def load(adapter: "str | None" = None):
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    # transformers supports this architecture itself, so none of the repository's code is run
    tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, revision=REVISION, trust_remote_code=False)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_ID, revision=REVISION, trust_remote_code=False, dtype="auto")
    if adapter:
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, adapter)
    return model.to(device).eval(), tokenizer


def generate(model, tokenizer, messages: list[dict]) -> tuple[str, float]:
    """The model's reply and the seconds it took."""
    inputs = tokenizer.apply_chat_template(
        messages, add_generation_prompt=True, enable_thinking=False,
        return_tensors="pt", return_dict=True).to(model.device)
    start = time.perf_counter()
    start_of_reply = inputs["input_ids"].shape[1]

    def line_finished(input_ids, scores, **kwargs):
        return is_complete(tokenizer.decode(input_ids[0][start_of_reply:], skip_special_tokens=True))

    output = model.generate(**inputs, **DECODING,
                            stopping_criteria=StoppingCriteriaList([line_finished]))
    seconds = time.perf_counter() - start
    reply = tokenizer.decode(output[0][start_of_reply:], skip_special_tokens=True)
    return reply, seconds

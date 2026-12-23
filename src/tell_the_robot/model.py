"""Load the pinned base model and ask it for one program."""

import time

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

MODEL_ID = "LiquidAI/LFM3-1.7B"
REVISION = "f72dfe953f534820b0cbbbff63b003fd2d43ced5"
DECODING = {"do_sample": False, "max_new_tokens": 150}


def load():
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    # transformers supports this architecture itself, so none of the repository's code is run
    tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, revision=REVISION, trust_remote_code=False)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_ID, revision=REVISION, trust_remote_code=False, dtype="auto")
    return model.to(device).eval(), tokenizer


def generate(model, tokenizer, messages: list[dict]) -> tuple[str, float]:
    """The model's reply and the seconds it took."""
    inputs = tokenizer.apply_chat_template(
        messages, add_generation_prompt=True, enable_thinking=False,
        return_tensors="pt", return_dict=True).to(model.device)
    start = time.perf_counter()
    output = model.generate(**inputs, **DECODING)
    seconds = time.perf_counter() - start
    reply = tokenizer.decode(output[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True)
    return reply, seconds

# Tell the Robot

**A 1.7B open language model, fine-tuned on a laptop to turn plain English into robot programs. Correct programs on 48 unseen instructions rose from 13 (27%) to 37 (77%).**

[Watch the demo](https://drive.google.com/file/d/1N52JMl5U9zcwUJpFdldO1hTJkpw4A8nh/view)

- **Scored by behaviour:** an answer counts only if the robot walks the same path on every test grid
- **Trained in 63 minutes** on an Apple M3 with 16 GB, using LoRA and 240 examples
- **Improved after real use:** trying the tool by hand exposed a weakness the test set missed. Version 2 raised casual wording from 15 to 22 out of 30
- **135 tests**, all offline

Type an instruction and get a short program for a robot on a grid.

A small open model, [LFM3-1.7B](https://huggingface.co/LiquidAI/LFM3-1.7B) by Liquid AI
(LFM Open License v1.0, revision `f72dfe953f534820b0cbbbff63b003fd2d43ced5`), is fine-tuned
with a LoRA adapter for this one task, then compared with the original model on inputs it did
not train on.

## The task

The input is one English instruction. The output is one program in the robot language below.
The model never sees the map, so a program has to work on any grid.

The robot stands on a square grid facing one direction. Some squares are blocked.
A **wall** is the edge of the grid or a blocked square.

## The robot language

| Command | Meaning |
|---|---|
| `MOVE` | Go forward one square |
| `BACK` | Go backward one square without turning |
| `LEFT`, `RIGHT` | Turn on the spot |
| `REPEAT n { ... }` | Do the block `n` times, where `n` is 2 to 20 |
| `UNTIL condition { ... }` | Repeat the block until the condition is true |
| `IF condition { ... }` | Do the block only if the condition is true |
| `IF condition { ... } ELSE { ... }` | Do one block or the other |
| `IMPOSSIBLE` | The robot cannot do what was asked. Always on its own |

The conditions are `WALL_AHEAD`, `WALL_LEFT`, `WALL_RIGHT` and `NOT condition`.
Blocks can be nested and cannot be empty.

## Examples

| Instruction | Program |
|---|---|
| Take two steps and turn right | `MOVE MOVE RIGHT` |
| Back up three squares | `REPEAT 3 { BACK }` |
| Turn around | `LEFT LEFT` |
| Walk until you hit a wall | `UNTIL WALL_AHEAD { MOVE }` |
| Walk a square with sides of 3 | `REPEAT 4 { REPEAT 3 { MOVE } RIGHT }` |
| Climb three stair steps to the left | `REPEAT 3 { MOVE LEFT MOVE RIGHT }` |
| If the way is clear, move, otherwise turn left | `IF WALL_AHEAD { LEFT } ELSE { MOVE }` |
| Walk until there is an opening on your right, then take it | `UNTIL NOT WALL_RIGHT { MOVE } RIGHT MOVE` |
| Jump over the box | `IMPOSSIBLE` |
| Go forward a bit | `IMPOSSIBLE` |

## Rules

- Moving into a wall leaves the robot where it is, and the program carries on.
- A program that never ends is stopped at a step limit and counts as wrong.
- Vague amounts ("a bit", "a few") are `IMPOSSIBLE`.
- A square with no turn direction given turns right.

## When is an answer correct?

The predicted and expected programs are both run on the same set of test grids. The answer is
correct only if the robot visits the same squares in the same order and ends facing the same
way on every grid. When the expected answer is `IMPOSSIBLE`, the model must answer `IMPOSSIBLE`.

## Setup and use

Requires [uv](https://docs.astral.sh/uv/). The first run downloads the base model. No API key
is needed to run the tool.

```bash
uv sync
uv run tell-the-robot                    # asks which model to use
uv run tell-the-robot --mode original
uv run tell-the-robot --mode adapted     # loads adapters/robot_v2/epoch_2
uv run tell-the-robot --help
```

At startup it shows the base model, the mode and, in adapted mode, the adapter. For each
instruction it prints the program and the time taken, says in plain English what the program
does, and shows the robot walking it on a demonstration map. The robot stays where the last instruction
left it, facing the same way; `reset` puts it back at the start. The map is seen from above,
but directions are the robot's own. The tool uses version 2 (see below) and gives both modes the
same casual prompt. Log lines go to `logs/tell_the_robot.log`; add
`--show-logs` to see them on screen.

## The data

`meta/muse-glimmer-1.5` (through OpenRouter) wrote 240 training, 36 validation and 48 test
examples over six categories: simple, repeat, until, if, combined and impossible. The model,
prompt and settings are saved in `data/generation.json`.

Examples with the same behaviour, or the same impossible request, stay in one split. Every
program was run through our parser and simulator, and a second model
(`mistralai/mistral-5-flash`) wrote its own answer for each instruction. Disagreements were
checked by hand before any model was scored, and the changes are in `data/corrections.md`.

```bash
uv run python -m tell_the_robot.generate --dry-run   # show the prompt and limits, call nothing
```

Generating again needs an OpenRouter key in `.env` (copy `.env.example`), and the script
will not overwrite existing data.

## The original model

The prompt was chosen on the validation set, out of 36:

| Prompt | Correct |
|---|---|
| The language rules | 3 |
| Rules plus written examples | 8 |
| Rules plus examples as earlier chat turns (chosen) | 11 |

Both models use this prompt, greedy decoding, at most 150 new tokens, no repetition penalty
and `bfloat16`.

## Training

LoRA with PEFT: rank 8, alpha 16, dropout 0.05 on the linear layers, learning rate 2e-4,
batch size 1 with gradients added up over 4 examples, 3 epochs, seed 1932. It took 63 minutes
on an Apple M3 with 16 GB. A tiny run on a few examples was done first to check the setup.
The full record, including the loss, is in `adapters/robot/training_record.json`.

| Epoch | Validation loss | Validation correct (of 36) |
|---|---|---|
| 1 | 0.111 | 22 |
| 2 (chosen) | 0.063 | 30 |
| 3 | 0.099 | 29 |

```bash
uv run python -m tell_the_robot.train --out adapters/new_run
```

## Results on the test set

Run after the adapter was chosen, and then a second time. Four of the eight `IMPOSSIBLE` test
items turned out to be close to training requests (carrying, hearing a sound, collecting and
taking objects), which the automatic check missed. They were replaced with unrelated requests
and the comparison was run again. Nothing was retrained. Both runs gave 13 and 37 of 48, with
the same failed cases. The first run is kept in `results/comparison_test_first_run.json`.

| | Original | Adapted |
|---|---|---|
| Correct (of 48) | 13 (27%) | 37 (77%) |
| Average time per example | 2.40 s | 1.79 s |

| Category (of 8) | Original | Adapted |
|---|---|---|
| simple | 0 | 4 |
| repeat | 0 | 4 |
| until | 0 | 8 |
| if | 4 | 8 |
| combined | 1 | 5 |
| impossible | 8 | 8 |

No example the original got right became wrong. Of the 11 failures, 4 involve "turn around"
(only 4 of the 240 training instructions mention turning around), 4 get a shape wrong and 3 are
long nested instructions.

```bash
uv run python -m tell_the_robot.compare --show   # show the saved results
uv run python -m tell_the_robot.compare          # run both models again
```

## Version 2: casual wording

### What happened

Trying the finished tool by hand showed a weakness the test set did not. Short, casual requests
such as `up 2`, `right` or `move left until you hit the wall` were answered `IMPOSSIBLE`, while
full sentences worked. The likely cause is our data: the instructions to the data generator
stressed precise, unambiguous sentences, so training and test examples share that tidy style.

### What casual words will mean

| Wording | Meaning |
|---|---|
| `go 2`, `forward 2`, `up 2` | Move forward two squares |
| `go right`, `move right` | Turn right, then move forward |
| `right` | Turn right |
| `down` | `IMPOSSIBLE` |

### Done so far

- Wrote a new casual test set (30) and validation set (24) in `data/v2/`, before any new
  training data. Phrases we had already seen fail are banned from them.
- Reviewed all 54 by hand. Five labels were wrong (for example, a rectangle that turned twice
  at each corner), and the second model had flagged all five. The changes are in
  `data/v2/corrections.md`.
- Replaced five `IMPOSSIBLE` items that paraphrased version 1 requests, which the exact-name
  check had missed. Both casual sets are now locked.

- Added 60 casual examples in `data/v2/train.json` (300 training examples in total). No
  training behaviour appears in any validation or test set.
- Retrained with the same settings as version 1, on a prompt that states the casual meanings.
  Training took 1 hour 47 minutes.

### Choosing the epoch (validation only)

| Model, casual prompt | Original validation (36) | Casual validation (24) | Total (60) |
|---|---|---|---|
| Version 1 adapter | 31 | 9 | 40 |
| Version 2, epoch 1 | 27 | 12 | 39 |
| **Version 2, epoch 2** | **32** | **15** | **47** |
| Version 2, epoch 3 | 32 | 14 | 46 |

Epoch 2 was chosen. It also had the lowest validation loss.

### Test results

Run once, after epoch 2 was chosen. All three models get the same casual prompt, decoding and
hardware. Because the prompt differs, the version 1 score here (36) is not the same as in the
table above (37), which used the prompt chosen for version 1.

| Test set | Original | Version 1 | Version 2 |
|---|---|---|---|
| Full sentences (48) | 15 (31%) | 36 (75%) | 38 (79%) |
| Casual wording (30) | 10 (33%) | 15 (50%) | 22 (73%) |

| Casual wording, by category (of 5) | Original | Version 1 | Version 2 |
|---|---|---|---|
| simple | 0 | 3 | 4 |
| repeat | 0 | 0 | 1 |
| until | 0 | 1 | 3 |
| if | 2 | 3 | 5 |
| combined | 3 | 3 | 4 |
| impossible | 5 | 5 | 5 |

- Version 2 is clearly better on casual wording. On full sentences the difference from
  version 1 is two examples, too small to call an improvement. That test set had already been
  run with version 1 before version 2 was built.
- Shapes are still the weakest: 1 of 5 casual `repeat` items. One full-sentence square that
  version 1 drew correctly is now wrong.
- `turn around` produces a long run of `LEFT` instead of two. It was kept out of the training
  data as a test item.
- The other casual failures drop a turn or miscount steps.

```bash
uv run python -m tell_the_robot.compare --three --show                  # full sentences
uv run python -m tell_the_robot.compare --three --show --data data/v2   # casual wording
```

The command-line tool loads version 2. After switching, four short phrases that had failed by
hand (never used in training) were tried: `right` and `move right` were correct, while `up 2`
(answered `IMPOSSIBLE`) and `move left until you hit the wall` were still wrong. To load
version 1 instead: `uv run tell-the-robot --mode adapted --adapter adapters/robot/epoch_2`.

## Limitations

- The overlap check for `IMPOSSIBLE` items compares request names exactly, so close
  paraphrases have to be caught by reading them.
- Instructions phrased unlike the training data are often refused or misread.
- "Turn around", shapes and long nested instructions are the weakest areas on the test set.
- The test sentences were written by the same model that wrote the training ones, so the score
  says how well the model handles that style, not how people in general would phrase things.

## Licence

This project is based on LFM3-1.7B by Liquid AI, under the
[LFM Open License v1.0](https://huggingface.co/LiquidAI/LFM3-1.7B).

## Tests

The tests run offline and need no API key.

```bash
uv run pytest
```

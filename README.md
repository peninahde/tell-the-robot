# Tell the Robot

Type an instruction in plain English and get a short program for a robot on a grid.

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

## Setup

Requires [uv](https://docs.astral.sh/uv/).

```bash
uv sync
cp .env.example .env
```

## Generating the data

The three splits are written by `deepseek/deepseek-v4.1-flash-1214` through OpenRouter:
240 training, 36 validation and 48 test examples over six categories.

```bash
uv run python -m tell_the_robot.generate --dry-run
uv run python -m tell_the_robot.generate
```

The dry run shows the model, prompt and limits without calling anything.

## Tests

The tests run offline and need no API key.

```bash
uv run pytest
```

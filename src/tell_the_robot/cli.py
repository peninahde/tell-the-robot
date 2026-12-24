"""Type an instruction, get a robot program from the original or the trained model.

    uv run tell-the-robot                    # asks which model to use
    uv run tell-the-robot --mode original
    uv run tell-the-robot --mode adapted
"""

import argparse
import json
import logging
from pathlib import Path

from rich import box
from rich.console import Console
from rich.markup import escape
from rich.panel import Panel
from rich.table import Table

from tell_the_robot import model as base
from tell_the_robot.display import DEMO_GRID, show_logo, show_robot
from tell_the_robot.logging_setup import setup_logging
from tell_the_robot.prompts import build_messages
from tell_the_robot.reply import program_line

logger = logging.getLogger("tell_the_robot.cli")

ROOT = Path(__file__).resolve().parents[2]
ADAPTER = ROOT / "adapters/robot_v2/epoch_2"  # chosen on validation
PROMPT = "casual_chat_examples"              # the prompt it was trained with, for both modes
LOG_FILE = ROOT / "logs/tell_the_robot.log"
MODES = ("original", "adapted")
EXIT_WORDS = ("exit", "quit")
RESET_WORD = "reset"
EXAMPLES = ("turn right",
            "go forward 3 steps",
            "back up 2 squares",
            "go forward until you reach a wall, then turn right",
            "draw a square with sides of 3 steps",
            "left then back 2",
            "fwd until wall ahead, then turn right")


def load_session(mode: str, adapter: Path):
    """Load the model and return a function: instruction -> (program, seconds)."""
    from transformers.utils import logging as transformers_logging
    transformers_logging.set_verbosity_error()
    transformers_logging.disable_progress_bar()

    train = json.loads((ROOT / "data/train.json").read_text(encoding="utf-8"))
    if mode == "adapted" and not (adapter / "adapter_config.json").is_file():
        raise FileNotFoundError(f"no adapter at {adapter} (adapter_config.json is missing)")
    model, tokenizer = base.load(str(adapter) if mode == "adapted" else None)

    def ask(instruction: str) -> tuple[str, float]:
        reply, seconds = base.generate(model, tokenizer, build_messages(PROMPT, instruction, train))
        return program_line(reply), seconds

    ask("Turn left.")  # the first answer is slow while the hardware warms up
    return ask


def choose_mode(console: Console) -> "str | None":
    """Ask which model to use. None if the user leaves instead."""
    console.print("[bold]Which model?[/]\n")
    console.print("  [cyan]1[/]  original   the model as downloaded")
    console.print("  [cyan]2[/]  adapted    the same model with our trained adapter\n")
    choices = {"1": "original", "2": "adapted", "original": "original", "adapted": "adapted"}
    while True:
        answer = console.input("[bold cyan]Choose 1 or 2 > [/]").strip().lower()
        if answer in EXIT_WORDS:
            return None
        if answer in choices:
            return choices[answer]
        console.print("[yellow]Please type 1 or 2, or exit.[/]")


def show_setup(console: Console, mode: str, adapter: Path, run_id: str) -> None:
    facts = Table(box=box.ROUNDED, show_header=False)
    facts.add_column(style="bold")
    facts.add_column(overflow="fold")
    facts.add_row("Base model", base.MODEL_ID)
    facts.add_row("Mode", mode)
    if mode == "adapted":
        shown = adapter.relative_to(ROOT) if adapter.is_relative_to(ROOT) else adapter
        facts.add_row("Adapter", escape(str(shown)))
    facts.add_row("Log", f"{LOG_FILE.relative_to(ROOT) if LOG_FILE.is_relative_to(ROOT) else LOG_FILE}"
                         f"  (run {run_id})")
    console.print()
    console.print(facts)


def show_error(console: Console, title: str, error: Exception) -> None:
    console.print(Panel(f"{type(error).__name__}: {escape(str(error))}\n\n"
                        "The full details are in the log file.",
                        title=title, border_style="red", expand=False))


def answer_loop(console: Console, ask) -> None:
    console.print("\nType an instruction for the robot, or [bold]exit[/] to leave.")
    console.print("[dim]The robot stays where the last instruction left it. "
                  "Type reset to put it back at the start.[/]")
    console.print("\nYou watch the map from above, but directions are [bold]the robot's own[/], "
                  "as if you were standing where it is:")
    console.print("[bold]forward[/] is wherever its arrow points, and [bold]left[/] and "
                  "[bold]right[/] turn it. There is no down, and 'up' (for forward) often fails.")
    console.print("\nTry:")
    for example in EXAMPLES:
        console.print(f"  [cyan]•[/] {example}")
    grid = DEMO_GRID
    while True:
        console.print()
        instruction = console.input("[bold cyan]you   > [/]").strip()
        if instruction.lower() in EXIT_WORDS:
            return
        if not instruction:
            continue
        if instruction.lower() == RESET_WORD:
            grid = DEMO_GRID
            logger.info("robot reset")
            console.print("[cyan]The robot is back at the start, facing up.[/]")
            continue
        logger.info("instruction: %s", instruction)
        try:
            with console.status("Thinking..."):
                program, seconds = ask(instruction)
        except Exception as error:
            logger.exception("inference failed")
            show_error(console, "Could not answer that instruction", error)
            continue
        logger.info("program in %.2fs: %s", seconds, program)
        shown = f"[bold green]{escape(program)}[/]" if program else "[yellow](no program)[/]"
        console.print(f"[bold green]robot >[/] {shown}")
        console.print(f"[dim]        {seconds:.2f} seconds[/]")
        if program:
            console.print()
            grid = show_robot(console, program, grid)


LAUNCH_HELP = """\
commands:
  uv sync                                  install the dependencies
  uv run tell-the-robot                    start, and choose a mode
  uv run tell-the-robot --mode original    the base model
  uv run tell-the-robot --mode adapted     the base model with the trained adapter
  uv run pytest                            run the tests (offline, no key needed)

The first run downloads the base model. The trained adapter is in
adapters/robot_v2/epoch_2 and loads by itself in adapted mode."""


def main(argv: "list[str] | None" = None, console: "Console | None" = None) -> int:
    parser = argparse.ArgumentParser(
        prog="tell-the-robot",
        description="Turn plain English instructions into programs for a robot on a grid.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=LAUNCH_HELP)
    parser.add_argument("--mode", choices=MODES, help="which model to use (asked if left out)")
    parser.add_argument("--adapter", type=Path, default=ADAPTER, help="adapter folder for adapted mode")
    parser.add_argument("--show-logs", action="store_true", help="also print the log lines on screen")
    args = parser.parse_args(argv)
    console = console or Console()
    run_id = setup_logging(LOG_FILE, to_screen=args.show_logs)

    show_logo(console)
    try:
        mode = args.mode or choose_mode(console)
        if mode is None:
            return 0
        adapter = args.adapter.resolve()
        show_setup(console, mode, adapter, run_id)
        logger.info("starting: model=%s mode=%s adapter=%s", base.MODEL_ID, mode,
                    adapter if mode == "adapted" else "none")
        try:
            with console.status("Loading the model..."):
                ask = load_session(mode, adapter)
        except Exception as error:
            logger.exception("loading failed")
            show_error(console, "Could not load the model", error)
            return 1
        answer_loop(console, ask)
    except (EOFError, KeyboardInterrupt):
        console.print()
    console.print("\n[cyan]Goodbye.[/]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

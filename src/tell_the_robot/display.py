"""How things look on screen: the opening logo and the comparison tables."""

import time
from dataclasses import replace

from rich import box
from rich.console import Console, Group
from rich.live import Live
from rich.markup import escape
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from tell_the_robot.describe import describe
from tell_the_robot.parser import IMPOSSIBLE, ProgramError, parse_program
from tell_the_robot.simulator import STEP_LIMIT, Grid, run_program

LOGO = r"""
    o
 .--|--.    ╺┳╸┏━╸╻  ╻     ╺┳╸╻ ╻┏━╸   ┏━┓┏━┓┏┓ ┏━┓╺┳╸
 | o o |     ┃ ┣╸ ┃  ┃      ┃ ┣━┫┣╸    ┣┳┛┃ ┃┣┻┓┃ ┃ ┃
 |  -  |     ╹ ┗━╸┗━╸┗━╸    ╹ ╹ ╹┗━╸   ╹┗╸┗━┛┗━┛┗━┛ ╹
 '-----'
  _| |_     plain English in, robot program out"""

SHOWN_CHARACTERS = 150  # the original model can ramble; the saved results keep the full reply


def show_logo(console: Console) -> None:
    console.print(Text(LOGO, style="bold cyan"))


# Every instruction is shown from this same start, on this same map
DEMO_GRID = Grid(start=(2, 6), facing="N", blocked=frozenset({(2, 1), (6, 2), (7, 5)}))

ARROWS = {"N": "▲", "E": "▶", "S": "▼", "W": "◀"}
FRAME_SECONDS = 0.25
LONGEST_ANIMATION = 5.0  # long programs play faster


def draw_grid(grid: Grid, states: tuple) -> Panel:
    """The map as it looks after the last of `states`."""
    visited = {square for square, _ in states}
    robot, facing = states[-1]
    picture = Text()
    for row in range(grid.height):
        for column in range(grid.width):
            square = (column, row)
            if square == robot:
                picture.append(ARROWS[facing] + " ", style="bold green")
            elif square in grid.blocked:
                picture.append("██", style="red")
            elif square == grid.start:
                picture.append("○ ", style="bold cyan")
            elif square in visited:
                picture.append("• ", style="yellow")
            else:
                picture.append("· ", style="dim")
        if row < grid.height - 1:
            picture.append("\n")
    return Panel(picture, expand=False, box=box.ROUNDED, padding=(0, 1))


def show_robot(console: Console, program_text: str, grid: Grid = DEMO_GRID) -> Grid:
    """The program in plain English, then the robot walking it (still picture if not a terminal).

    Returns the grid with the robot where it ended up, facing the way it ended up.
    """
    try:
        program = parse_program(program_text)
    except ProgramError as error:
        console.print(f"[yellow]That is not a valid robot program ({escape(str(error))}), "
                      "so there is nothing to draw.[/]")
        return grid
    console.print(f"[bold]In words:[/] {escape(describe(program))}")
    if program == IMPOSSIBLE:
        return grid
    result = run_program(program, grid)
    legend = Text("○ start   ▲ robot, pointing the way it faces   ██ blocked\nWalking into a block or the edge does nothing.", style="dim")
    if console.is_terminal:
        delay = min(FRAME_SECONDS, LONGEST_ANIMATION / len(result.states))
        with Live(draw_grid(grid, result.states[:1]), console=console, auto_refresh=False) as live:
            for step in range(1, len(result.states) + 1):
                live.update(draw_grid(grid, result.states[:step]), refresh=True)
                time.sleep(delay)
        console.print(legend)
    else:
        console.print(Group(draw_grid(grid, result.states), legend))
    if not result.finished:
        console.print(f"[yellow]Stopped after {STEP_LIMIT} steps: this program never ends.[/]")
    square, facing = result.states[-1]
    return replace(grid, start=square, facing=facing)


def show_comparison(console: Console, report: dict, categories: list[str]) -> None:
    """Every example with each answer, then the scores. `categories` is one per example."""
    versions = report.get("versions", [["original", "Original"], ["adapted", "Adapted"]])
    console.print()
    examples = Table(title=f"Every {report['split']} example", box=box.ROUNDED, show_lines=True)
    examples.add_column("#", justify="right", style="dim")
    for heading in ("Instruction", "Expected", *(f"{label} model" for _, label in versions)):
        examples.add_column(heading, ratio=1, overflow="fold")
    examples.expand = True
    for index, row in enumerate(report["original"]["answers"]):
        cells = [str(index + 1), escape(row["instruction"]), escape(row["expected"])]
        for version, _ in versions:
            answer = report[version]["answers"][index]
            mark = "[green]✔ right[/]" if answer["correct"] else "[red]✘ wrong[/]"
            cells.append(f"{mark}\n{escape(answer['answer'][:SHOWN_CHARACTERS])}")
        examples.add_row(*cells)
    console.print(examples)
    console.print()

    kinds = Table(title="Correct answers by kind of instruction", box=box.ROUNDED)
    kinds.add_column("Kind")
    for _, label in versions:
        kinds.add_column(label, justify="right")
    for kind in dict.fromkeys(categories):
        members = [i for i, category in enumerate(categories) if category == kind]
        kinds.add_row(kind, *(
            f"{sum(report[v]['answers'][i]['correct'] for i in members)} / {len(members)}"
            for v, _ in versions))
    console.print(kinds)
    console.print()

    summary = Table(title="Summary", box=box.ROUNDED)
    summary.add_column("Version")
    for heading in ("Examples", "Correct", "Score", "Average time"):
        summary.add_column(heading, justify="right")
    for version, label in versions:
        result = report[version]
        summary.add_row(label, str(result["count"]), str(result["correct"]),
                        f"{result['score']:.0%}", f"{result['average_seconds']:.2f} s")
    console.print(summary)
    console.print()
    for version, label in versions:
        failed = ", ".join(map(str, report[version]["failed"])) or "none"
        console.print(f"[bold]{label} failed cases:[/] {failed}")
    console.print(f"[bold]Hardware:[/] {escape(report['hardware'])}")
    trained = report["training_seconds"]
    if isinstance(trained, dict):
        labels = dict(versions)
        times = ", ".join(f"{labels[v]} {seconds / 60:.0f} minutes" for v, seconds in trained.items())
    else:
        times = f"{trained / 60:.0f} minutes"
    console.print(f"[bold]Training time:[/] {times}")

"""How things look on screen: the opening logo and the comparison tables."""

from rich import box
from rich.console import Console
from rich.markup import escape
from rich.table import Table
from rich.text import Text

LOGO = r"""
████████╗███████╗██╗     ██╗         ████████╗██╗  ██╗███████╗
╚══██╔══╝██╔════╝██║     ██║         ╚══██╔══╝██║  ██║██╔════╝
   ██║   █████╗  ██║     ██║            ██║   ███████║█████╗
   ██║   ██╔══╝  ██║     ██║            ██║   ██╔══██║██╔══╝
   ██║   ███████╗███████╗███████╗       ██║   ██║  ██║███████╗
   ╚═╝   ╚══════╝╚══════╝╚══════╝       ╚═╝   ╚═╝  ╚═╝╚══════╝
██████╗  ██████╗ ██████╗  ██████╗ ████████╗
██╔══██╗██╔═══██╗██╔══██╗██╔═══██╗╚══██╔══╝
██████╔╝██║   ██║██████╔╝██║   ██║   ██║
██╔══██╗██║   ██║██╔══██╗██║   ██║   ██║
██║  ██║╚██████╔╝██████╔╝╚██████╔╝   ██║
╚═╝  ╚═╝ ╚═════╝ ╚═════╝  ╚═════╝    ╚═╝

       o
       |
   .-------.
   |  o o  |     plain English in, robot program out
   |   -   |
   '-------'
     _| |_
"""

VERSIONS = ("original", "adapted")
SHOWN_CHARACTERS = 150  # the original model can ramble; the saved results keep the full reply


def show_logo(console: Console) -> None:
    console.print(Text(LOGO, style="bold cyan"))


def show_comparison(console: Console, report: dict, categories: list[str]) -> None:
    """Every example with both answers, then the scores. `categories` is one per example."""
    console.print()
    examples = Table(title=f"Every {report['split']} example", box=box.ROUNDED, show_lines=True)
    examples.add_column("#", justify="right", style="dim")
    for heading in ("Instruction", "Expected", "Original model", "Adapted model"):
        examples.add_column(heading, ratio=1, overflow="fold")
    examples.expand = True
    for index, row in enumerate(report["original"]["answers"]):
        cells = [str(index + 1), escape(row["instruction"]), escape(row["expected"])]
        for version in VERSIONS:
            answer = report[version]["answers"][index]
            mark = "[green]✔ right[/]" if answer["correct"] else "[red]✘ wrong[/]"
            cells.append(f"{mark}\n{escape(answer['answer'][:SHOWN_CHARACTERS])}")
        examples.add_row(*cells)
    console.print(examples)
    console.print()

    kinds = Table(title="Correct answers by kind of instruction", box=box.ROUNDED)
    kinds.add_column("Kind")
    kinds.add_column("Original", justify="right")
    kinds.add_column("Adapted", justify="right")
    for kind in dict.fromkeys(categories):
        members = [i for i, category in enumerate(categories) if category == kind]
        kinds.add_row(kind, *(
            f"{sum(report[v]['answers'][i]['correct'] for i in members)} / {len(members)}"
            for v in VERSIONS))
    console.print(kinds)
    console.print()

    summary = Table(title="Summary", box=box.ROUNDED)
    summary.add_column("Version")
    for heading in ("Examples", "Correct", "Score", "Average time"):
        summary.add_column(heading, justify="right")
    for version, label in zip(VERSIONS, ("Original", "Adapted")):
        result = report[version]
        summary.add_row(label, str(result["count"]), str(result["correct"]),
                        f"{result['score']:.0%}", f"{result['average_seconds']:.2f} s")
    console.print(summary)
    console.print()
    for version, label in zip(VERSIONS, ("Original", "Adapted")):
        failed = ", ".join(map(str, report[version]["failed"])) or "none"
        console.print(f"[bold]{label} failed cases:[/] {failed}")
    console.print(f"[bold]Hardware:[/] {escape(report['hardware'])}")
    console.print(f"[bold]Training time:[/] {report['training_seconds'] / 60:.0f} minutes")

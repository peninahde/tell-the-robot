"""The command-line tool, with a fake model so nothing is loaded."""

import io

import pytest
from rich.console import Console

from tell_the_robot import cli


@pytest.fixture(autouse=True)
def log_to_a_temporary_file(tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "LOG_FILE", tmp_path / "cli.log")


def run(monkeypatch, typed, arguments, load):
    monkeypatch.setattr(cli, "load_session", load)
    lines = iter(typed)
    console = Console(file=io.StringIO(), width=120)
    console.input = lambda prompt="": next(lines)
    code = cli.main(arguments, console=console)
    return code, console.file.getvalue()


def fake_model(mode, adapter):
    return lambda instruction: ("MOVE MOVE", 1.25)


def test_startup_names_the_base_model_mode_and_adapter_then_answers_until_exit(monkeypatch):
    code, screen = run(monkeypatch, ["go two steps", "", "exit"], ["--mode", "adapted"], fake_model)

    assert code == 0
    assert "LiquidAI/LFM3-1.7B" in screen and "adapted" in screen and "epoch_2" in screen
    assert screen.count("MOVE MOVE") == 1  # the blank line was not sent to the model
    assert "1.25 seconds" in screen


def test_original_mode_can_be_chosen_on_the_opening_screen_and_shows_no_adapter(monkeypatch):
    code, screen = run(monkeypatch, ["7", "1", "exit"], [], fake_model)

    assert code == 0
    assert "Please type 1 or 2" in screen
    assert "original" in screen and "Adapter" not in screen


def test_a_model_that_cannot_be_loaded_says_what_failed(monkeypatch):
    def broken(mode, adapter):
        raise FileNotFoundError("no adapter at somewhere")

    code, screen = run(monkeypatch, [], ["--mode", "adapted"], broken)

    assert code == 1
    assert "Could not load the model" in screen and "no adapter at somewhere" in screen


def test_a_failed_answer_says_what_failed_and_the_next_instruction_still_works(monkeypatch):
    def flaky(mode, adapter):
        def ask(instruction):
            if instruction == "bad":
                raise RuntimeError("out of memory")
            return "LEFT", 0.5
        return ask

    code, screen = run(monkeypatch, ["bad", "turn left", "exit"], ["--mode", "original"], flaky)

    assert code == 0
    assert "out of memory" in screen and "LEFT" in screen


def test_each_answer_is_explained_in_words_and_drawn_or_said_to_be_unreadable(monkeypatch):
    def answers(mode, adapter):
        return lambda instruction: ({"good": "MOVE RIGHT", "bad": "MOVE 3"}[instruction], 0.5)

    code, screen = run(monkeypatch, ["good", "bad", "exit"], ["--mode", "adapted"], answers)

    assert code == 0
    assert "Move forward one square, then turn right." in screen and "▶" in screen
    assert "not a valid robot program" in screen


def test_the_robot_keeps_its_place_and_direction_until_reset(monkeypatch):
    drawn_from = []
    real = cli.show_robot

    def watched(console, program, grid):
        drawn_from.append((grid.start, grid.facing))
        return real(console, program, grid)

    monkeypatch.setattr(cli, "show_robot", watched)

    def answers(mode, adapter):
        return lambda instruction: ({"turn": "RIGHT", "walk": "MOVE"}[instruction], 0.5)

    code, screen = run(monkeypatch, ["turn", "walk", "walk", "reset", "walk", "exit"],
                       ["--mode", "adapted"], answers)

    assert code == 0
    assert drawn_from == [((2, 6), "N"), ((2, 6), "E"), ((3, 6), "E"), ((2, 6), "N")]

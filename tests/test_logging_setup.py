import logging

from tell_the_robot.logging_setup import setup_logging


def test_each_log_line_carries_level_run_id_and_module(tmp_path):
    log_file = tmp_path / "logs" / "run.log"
    run_id = setup_logging(log_file)

    logging.getLogger("tell_the_robot.example").info("model loaded")

    line = log_file.read_text().strip()
    assert f"INFO    run={run_id} tell_the_robot.example: model loaded" in line


def test_logged_exceptions_keep_their_details(tmp_path):
    log_file = tmp_path / "run.log"
    setup_logging(log_file)

    try:
        raise ValueError("adapter folder is missing")
    except ValueError:
        logging.getLogger("tell_the_robot.example").exception("loading failed")

    text = log_file.read_text()
    assert "loading failed" in text
    assert "ValueError: adapter folder is missing" in text


def test_setting_up_logging_again_does_not_repeat_lines(tmp_path):
    log_file = tmp_path / "run.log"
    setup_logging(log_file)
    setup_logging(log_file)

    logging.getLogger("tell_the_robot.example").info("only once")

    assert log_file.read_text().count("only once") == 1

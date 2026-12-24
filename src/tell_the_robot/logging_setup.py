"""Logging for every command: a timestamp, level, run ID and module on each line.

The run ID ties together all the lines written by one run. Lines go to the screen (stderr)
and are appended to a log file, so a run can be followed afterwards.
"""

import logging
import uuid
from pathlib import Path

LOG_FORMAT = "%(asctime)s %(levelname)-7s run=%(run_id)s %(name)s: %(message)s"
DEFAULT_LOG_FILE = Path("logs/tell_the_robot.log")


class _RunIdFilter(logging.Filter):
    def __init__(self, run_id: str) -> None:
        super().__init__()
        self._run_id = run_id

    def filter(self, record: logging.LogRecord) -> bool:
        record.run_id = self._run_id
        return True


def setup_logging(log_file: Path = DEFAULT_LOG_FILE, level: int = logging.INFO,
                  to_screen: bool = True) -> str:
    """Send this package's logs to `log_file` and usually the screen. Returns the new run ID."""
    run_id = uuid.uuid4().hex[:8]
    log_file.parent.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger("tell_the_robot")
    logger.setLevel(level)
    for old_handler in list(logger.handlers):
        logger.removeHandler(old_handler)
        old_handler.close()

    handlers = [logging.FileHandler(log_file, encoding="utf-8")]
    if to_screen:
        handlers.append(logging.StreamHandler())
    for handler in handlers:
        handler.setFormatter(logging.Formatter(LOG_FORMAT))
        handler.addFilter(_RunIdFilter(run_id))
        logger.addHandler(handler)
    return run_id

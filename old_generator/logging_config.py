import logging
import os
import sys
from copy import copy

TIMING_LEVEL = 25

_LEVEL_COLORS = {
    logging.DEBUG: "\033[36m",
    logging.INFO: "\033[32m",
    logging.WARNING: "\033[33m",
    logging.ERROR: "\033[31m",
    logging.CRITICAL: "\033[1;31m",
    TIMING_LEVEL: "\033[35m",
}
_RESET = "\033[0m"


class LevelColorFormatter(logging.Formatter):
    """Colorize only the log level name."""

    def __init__(self, use_colors: bool) -> None:
        super().__init__("%(levelname)s: [%(name)s] %(message)s")
        self.use_colors = use_colors

    def format(self, record: logging.LogRecord) -> str:
        if not self.use_colors:
            return super().format(record)

        record = copy(record)
        color = _LEVEL_COLORS.get(record.levelno)

        if color is not None:
            record.levelname = f"{color}{record.levelname}{_RESET}"

        return super().format(record)


def _supports_color(stream) -> bool:
    if "NO_COLOR" in os.environ:
        return False

    if os.environ.get("TERM", "").lower() == "dumb":
        return False

    if os.environ.get("FORCE_COLOR"):
        return True

    if os.environ.get("GITHUB_ACTIONS", "").lower() == "true":
        return True

    return bool(getattr(stream, "isatty", lambda: False)())


def configure_logging() -> None:
    """Configure console logging for the generator."""
    logging.addLevelName(TIMING_LEVEL, "TIMING")

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(LevelColorFormatter(_supports_color(sys.stdout)))

    logging.basicConfig(
        level=logging.INFO,
        handlers=[handler],
        force=True,
    )

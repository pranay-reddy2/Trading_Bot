

import logging
import os
from logging.handlers import RotatingFileHandler

LOG_DIR = os.path.join(os.path.dirname(__file__), "..", "logs")
LOG_FILE = os.path.join(LOG_DIR, "trading_bot.log")

_CONFIGURED = False


def setup_logging(level: int = logging.DEBUG) -> logging.Logger:
    """
    Call once at startup.  Returns the root 'trading_bot' logger.
    Logs go to both the console (INFO+) and a rotating file (DEBUG+).
    """
    global _CONFIGURED

    logger = logging.getLogger("trading_bot")

    if _CONFIGURED:
        return logger

    logger.setLevel(level)

    os.makedirs(LOG_DIR, exist_ok=True)

    fmt = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    fh = RotatingFileHandler(LOG_FILE, maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8")
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(fmt)

    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    ch.setFormatter(fmt)

    logger.addHandler(fh)
    logger.addHandler(ch)

    _CONFIGURED = True
    logger.debug("Logging initialised. Log file: %s", os.path.abspath(LOG_FILE))
    return logger

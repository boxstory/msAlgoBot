"""
Logging setup for msAlgoBot.
"""
import os
import logging
from datetime import datetime
from config.settings import LOG_LEVEL, LOG_DIR


def setup_logger(name: str = "msAlgoBot") -> logging.Logger:
    """Setup logger with file and console handlers."""
    os.makedirs(LOG_DIR, exist_ok=True)

    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, LOG_LEVEL, logging.INFO))

    # Console handler
    console = logging.StreamHandler()
    console.setLevel(logging.INFO)
    console.setFormatter(logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(message)s",
        datefmt="%H:%M:%S",
    ))

    # File handler (daily log file)
    today = datetime.now().strftime("%Y-%m-%d")
    file_handler = logging.FileHandler(os.path.join(LOG_DIR, f"{today}.log"))
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(logging.Formatter(
        "%(asctime)s | %(name)s | %(levelname)-8s | %(message)s",
    ))

    if not logger.handlers:
        logger.addHandler(console)
        logger.addHandler(file_handler)

    return logger

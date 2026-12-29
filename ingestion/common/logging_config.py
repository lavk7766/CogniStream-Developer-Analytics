
import logging

from logging.handlers import RotatingFileHandler
from pathlib import Path


def configure_logging(
    name: str = "cognistream",
    log_file: str | Path = "logs/ingestion.log",
    level: int = logging.INFO,
) -> logging.Logger:
    """Configure console and rotating file logging."""

    logger = logging.getLogger(name)
    logger.setLevel(level)
    logger.propagate = False

    # Avoid duplicate handlers on repeated configuration.
    if any(
        getattr(handler, "_cognistream_handler", False)
        for handler in logger.handlers
    ):
        return logger

    log_path = Path(log_file)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    file_handler = RotatingFileHandler(
        log_path,
        maxBytes=1_000_000,
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)

    for handler in (console_handler, file_handler):
        handler._cognistream_handler = True
        logger.addHandler(handler)

    return logger

"""
HireLens AI – Structured logging configuration.

Configures the root logger once at application startup.
All modules obtain their own child logger via logging.getLogger(__name__).
"""

import logging
import sys
from app.core.config import settings


def configure_logging() -> None:
    """
    Sets up structured console logging.
    In production, swap the handler for a JSON log formatter
    (e.g. python-json-logger) or ship logs to an aggregator.
    """
    log_level = logging.DEBUG if settings.APP_DEBUG else logging.INFO

    fmt = "%(asctime)s  %(levelname)-8s  %(name)s – %(message)s"
    date_fmt = "%Y-%m-%d %H:%M:%S"

    logging.basicConfig(
        level=log_level,
        format=fmt,
        datefmt=date_fmt,
        handlers=[logging.StreamHandler(sys.stdout)],
    )

    # Silence noisy third-party loggers
    for lib in ("uvicorn.access", "httpx", "httpcore"):
        logging.getLogger(lib).setLevel(logging.WARNING)

    logging.getLogger(__name__).info(
        "Logging configured | level=%s | env=%s",
        logging.getLevelName(log_level),
        settings.APP_ENV,
    )

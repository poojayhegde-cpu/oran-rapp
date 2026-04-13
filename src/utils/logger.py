"""Structured logging setup."""

import logging
import sys
from typing import Any

import structlog
from pythonjsonlogger import jsonlogger

from src.utils.config import settings


def setup_logging() -> None:
    """Configure structured logging with JSON output."""

    # Configure structlog
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.processors.JSONRenderer(),
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    # Configure stdlib logging
    root_logger = logging.getLogger()
    root_logger.setLevel(settings.log_level.upper())

    # JSON handler for stdout
    json_handler = logging.StreamHandler(sys.stdout)
    json_handler.setFormatter(
        jsonlogger.JsonFormatter(
            "%(timestamp)s %(level)s %(name)s %(message)s",
            timestamp=True,
        )
    )

    # Clear existing handlers
    root_logger.handlers = []
    root_logger.addHandler(json_handler)


def get_logger(name: str) -> Any:
    """Get a logger instance."""
    return structlog.get_logger(name)

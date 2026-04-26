"""Logging setup for the backend application."""

from __future__ import annotations

import logging
import logging.config
from typing import Any


def build_logging_config(*, debug: bool) -> dict[str, Any]:
    """Return a ``logging.config.dictConfig`` payload.

    A human-readable formatter is used in debug mode; a more compact
    key=value formatter is used otherwise.

    TODO(v2): JSON formatter for production — see ARCHITECTURE.md §7.
    Tracked in REVIEW.md L-2.
    """
    formatter = (
        "%(asctime)s %(levelname)s %(name)s :: %(message)s"
        if debug
        else "%(asctime)s %(levelname)s %(name)s %(message)s"
    )
    return {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "default": {"format": formatter},
        },
        "handlers": {
            "console": {
                "class": "logging.StreamHandler",
                "formatter": "default",
            },
        },
        "root": {
            "handlers": ["console"],
            "level": "DEBUG" if debug else "INFO",
        },
        "loggers": {
            "app": {
                "handlers": ["console"],
                "level": "DEBUG" if debug else "INFO",
                "propagate": False,
            },
            "uvicorn": {
                "handlers": ["console"],
                "level": "INFO",
                "propagate": False,
            },
            "uvicorn.error": {
                "handlers": ["console"],
                "level": "INFO",
                "propagate": False,
            },
            "uvicorn.access": {
                "handlers": ["console"],
                "level": "WARNING",
                "propagate": False,
            },
        },
    }


def configure_logging(*, debug: bool) -> None:
    """Apply the logging configuration to the root logger."""
    logging.config.dictConfig(build_logging_config(debug=debug))

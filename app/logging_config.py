import logging
import re

import structlog

_SECRET_KEYS = re.compile(r"(password|token|secret)", re.IGNORECASE)


def _redact(_, __, event_dict):
    for key in list(event_dict):
        if _SECRET_KEYS.search(key):
            event_dict[key] = "[REDACTED]"
    return event_dict


def configure_logging() -> None:
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            _redact,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )

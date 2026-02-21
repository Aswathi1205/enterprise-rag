"""
app/core/logging_config.py
===========================
Structured logging setup.

WHY structured logging?
- JSON logs can be indexed by tools like CloudWatch, Datadog, ELK.
- Each log line carries consistent fields (timestamp, level, service).
- Far easier to query than free-form text in production.
"""
import logging
import sys


def setup_logging(level: str = "INFO") -> None:
    """Configure root logger. Call once at app startup."""
    log_format = (
        "%(asctime)s | %(levelname)-8s | %(name)s:%(lineno)d | %(message)s"
    )
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format=log_format,
        handlers=[logging.StreamHandler(sys.stdout)],
    )
    # Quieten verbose third-party loggers
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """Factory — returns a named logger. Use: logger = get_logger(__name__)"""
    return logging.getLogger(name)

"""Structured logging setup with automatic secret/token redaction."""

from __future__ import annotations

import logging
import re

_REDACT_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"Bearer\s+[A-Za-z0-9._\-]+", re.IGNORECASE), "Bearer [REDACTED]"),
    (re.compile(r"postgresql(?:\+\w+)?://\S+", re.IGNORECASE), "[REDACTED_DATABASE_URL]"),
    (
        re.compile(r"(password|secret|token|authorization)\s*[:=]\s*\S+", re.IGNORECASE),
        r"\1=[REDACTED]",
    ),
    (re.compile(r"\$argon2id\$\S+"), "[REDACTED_HASH]"),
)


class SecretRedactionFilter(logging.Filter):
    """Scrub credentials, tokens, hashes, and connection URIs from log messages."""

    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        for pattern, replacement in _REDACT_PATTERNS:
            message = pattern.sub(replacement, message)
        record.msg = message
        record.args = ()
        return True


def configure_logging(*, debug: bool = False) -> None:
    """Configure concise structured application logging without sensitive data."""
    root = logging.getLogger()
    if not root.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter(
                "%(asctime)s level=%(levelname)s logger=%(name)s %(message)s"
            )
        )
        root.addHandler(handler)
    root.setLevel(logging.DEBUG if debug else logging.INFO)
    redactor = SecretRedactionFilter()
    for handler in root.handlers:
        if not any(isinstance(f, SecretRedactionFilter) for f in handler.filters):
            handler.addFilter(redactor)

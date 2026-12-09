import json
import logging
import re
import sys
import time
from typing import Any

# Regex patterns to scrub sensitive data from production logs
SENSITIVE_PATTERNS = [
    (re.compile(r"Bearer\s+[A-Za-z0-9-_=]+\.[A-Za-z0-9-_=]+\.?[A-Za-z0-9-_.+/=]*", re.IGNORECASE), "Bearer [REDACTED_TOKEN]"),
    (re.compile(r'("?password"?|"?token"?|"?secret"?|"?api_key"?|"?access_token"?):\s*[\'"][^\'"]+[\'"]', re.IGNORECASE), r'\1: "[REDACTED]"'),
    (re.compile(r"(password|secret|key|token)=([^\s&]+)", re.IGNORECASE), r"\1=[REDACTED]"),
]


def sanitize_log_message(message: str) -> str:
    """Scrub sensitive credentials, tokens, and authorization headers from logs."""
    if not isinstance(message, str):
        return str(message)
    sanitized = message
    for pattern, replacement in SENSITIVE_PATTERNS:
        sanitized = pattern.sub(replacement, sanitized)
    return sanitized


class JSONLogFormatter(logging.Formatter):
    """Structured JSON formatter for CloudWatch and container log aggregators."""

    def format(self, record: logging.LogRecord) -> str:
        record_msg = record.getMessage()
        clean_msg = sanitize_log_message(record_msg)

        log_payload: dict[str, Any] = {
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(record.created)),
            "level": record.levelname,
            "logger": record.name,
            "message": clean_msg,
            "source": f"{record.filename}:{record.lineno}",
        }

        if hasattr(record, "request_id") and record.request_id:
            log_payload["request_id"] = record.request_id

        if record.exc_info:
            log_payload["exception"] = self.formatException(record.exc_info)

        return json.dumps(log_payload)


class TextSanitizingFormatter(logging.Formatter):
    """Human-readable formatter that scrubs sensitive credentials from output."""

    def format(self, record: logging.LogRecord) -> str:
        formatted = super().format(record)
        return sanitize_log_message(formatted)


def setup_logging(log_level: str = "INFO", log_format: str = "text") -> logging.Logger:
    """Configure standardized application logging with optional JSON formatting."""
    numeric_level = getattr(logging, log_level.upper(), logging.INFO)

    handler = logging.StreamHandler(sys.stdout)
    if log_format.lower() == "json":
        handler.setFormatter(JSONLogFormatter())
    else:
        text_format = "[%(asctime)s] [%(levelname)s] [%(name)s] [%(filename)s:%(lineno)d] %(message)s"
        handler.setFormatter(TextSanitizingFormatter(text_format))

    root_logger = logging.getLogger()
    root_logger.setLevel(numeric_level)
    root_logger.handlers = [handler]

    app_logger = logging.getLogger("ai_interview_intelligence")
    app_logger.setLevel(numeric_level)
    return app_logger


logger = logging.getLogger("ai_interview_intelligence")

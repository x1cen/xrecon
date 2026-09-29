"""
Central logging setup for XRecon.

- Console: human readable, INFO+.
- logs/xrecon.log: everything INFO+, rotated at 10 MB x 10 backups.
- logs/xrecon-error.log: ERROR+ only, rotated at 10 MB x 10 backups.
- logs/xrecon-security.log: structured JSON events from the `xrecon.security`
  logger only (auth failures, rate limit hits, path traversal attempts...),
  rotated at 10 MB x 20 backups — safe to ship to a SIEM.

Domain loggers:
    xrecon            root app logger
    xrecon.api        dashboard/API layer
    xrecon.bot        telegram bot handlers
    xrecon.security   auth events, rate limiting, suspicious input
    xrecon.db         database engine/migrations
"""

import json
import logging
import logging.handlers
from datetime import datetime, timezone
from pathlib import Path

_LOG_DIR = Path(__file__).resolve().parent.parent / "logs"
_MAX_BYTES = 10 * 1024 * 1024
_configured = False


class JsonFormatter(logging.Formatter):
    """Compact JSON lines for machine consumption (SIEM / log shipping)."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        ctx = getattr(record, "context", None)
        if isinstance(ctx, dict):
            payload["context"] = ctx
        return json.dumps(payload, ensure_ascii=False, default=str)


def setup_logging(level: int = logging.INFO) -> None:
    """Idempotent logging bootstrap called once at app startup."""
    global _configured
    if _configured:
        return

    try:
        _LOG_DIR.mkdir(parents=True, exist_ok=True)
        log_dir_ok = True
    except OSError:
        log_dir_ok = False

    console = logging.StreamHandler()
    console.setLevel(level)
    console.setFormatter(logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    ))

    root = logging.getLogger()
    root.setLevel(level)
    for h in list(root.handlers):
        root.removeHandler(h)
    root.addHandler(console)

    if log_dir_ok:
        app_file = logging.handlers.RotatingFileHandler(
            _LOG_DIR / "xrecon.log", maxBytes=_MAX_BYTES, backupCount=10, encoding="utf-8"
        )
        app_file.setLevel(level)
        app_file.setFormatter(logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s [%(funcName)s:%(lineno)d]: %(message)s"
        ))
        root.addHandler(app_file)

        error_file = logging.handlers.RotatingFileHandler(
            _LOG_DIR / "xrecon-error.log", maxBytes=_MAX_BYTES, backupCount=10, encoding="utf-8"
        )
        error_file.setLevel(logging.ERROR)
        error_file.setFormatter(logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s [%(funcName)s:%(lineno)d]: %(message)s\n"
        ))
        root.addHandler(error_file)

        # Dedicated security logger: JSON file + console, not propagated to
        # root (so events are not written twice into xrecon.log).
        sec_logger = logging.getLogger("xrecon.security")
        sec_file = logging.handlers.RotatingFileHandler(
            _LOG_DIR / "xrecon-security.log", maxBytes=_MAX_BYTES, backupCount=20, encoding="utf-8"
        )
        sec_file.setLevel(logging.INFO)
        sec_file.setFormatter(JsonFormatter())
        sec_logger.addHandler(sec_file)
        sec_logger.addHandler(console)
        sec_logger.setLevel(logging.INFO)
        sec_logger.propagate = False

    # Tone down noisy third-party loggers
    logging.getLogger("pyrogram").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)

    _configured = True


def log_security_event(event: str, level: int = logging.INFO, **context) -> None:
    """Log a structured security event to the JSON security log + console."""
    logging.getLogger("xrecon.security").log(
        level,
        f"{event} | " + " ".join(f"{k}={v}" for k, v in context.items()),
        extra={"context": {"event": event, **context}},
    )

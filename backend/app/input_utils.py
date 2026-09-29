"""Small shared input-hardening helpers."""

from pathlib import Path
from typing import Optional
from urllib.parse import urlparse


def escape_like(value: str) -> str:
    """Escape LIKE/ILIKE wildcards so user input can't force full-table scans."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def confine_to_base_dir(path: str, base_dir: str) -> Optional[Path]:
    """
    Resolve `path` and allow it only when it lives inside `base_dir`.
    Returns the resolved Path, or None when it escapes the base dir
    (absolute paths elsewhere, `..` traversal, symlinks pointing out, etc.).
    """
    if not path or not path.strip():
        return None
    try:
        base = Path(base_dir).resolve()
        candidate = Path(path).resolve()
        if candidate == base or base in candidate.parents:
            return candidate
        return None
    except (OSError, ValueError):
        return None


def is_allowed_http_endpoint(url: str, allowed_hosts: list[str]) -> bool:
    """
    SSRF guard for admin-configurable API endpoints (e.g. Telegram Bot API).
    Accepts only absolute http(s) URLs whose host matches the allow-list.
    """
    if not url or not url.strip():
        return False
    try:
        parsed = urlparse(url.strip())
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            return False
        host = (parsed.hostname or "").lower().rstrip(".")
        return host in [h.lower().rstrip(".") for h in allowed_hosts]
    except ValueError:
        return False

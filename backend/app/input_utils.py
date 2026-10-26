"""Small shared input-hardening helpers and search input validators."""

import re
from pathlib import Path
from typing import Optional, Tuple
from urllib.parse import urlparse

_PERSIAN_ARABIC_DIGITS = str.maketrans(
    "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩",
    "01234567890123456789",
)


def normalize_digits(text: str) -> str:
    """Convert Persian and Arabic numerals to ASCII 0-9."""
    if not text:
        return ""
    return str(text).translate(_PERSIAN_ARABIC_DIGITS)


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


def validate_search_query(raw_query: str, field: Optional[str] = None) -> Tuple[bool, str, Optional[str]]:
    """
    Validate and sanitize user search input based on targeted field.
    Guards against trivial queries (e.g. single character 'a'), junk symbols,
    and field-specific format mismatches.

    Returns:
        (is_valid: bool, sanitized_query: str, error_message_key: Optional[str])
    """
    if raw_query is None:
        return False, "", "query_empty"

    q = str(raw_query).strip()
    if not q:
        return False, "", "query_empty"

    if len(q) > 150:
        return False, q[:150], "query_too_long"

    f = (field or "").lower().strip().replace("-", "_")

    # 1. Username fields (e.g. username, uname, handle, screen_name)
    is_username_field = (
        "username" in f
        or "uname" in f
        or f in ("user", "handle", "screen_name", "telegram_username", "instagram_username")
    )
    if is_username_field:
        clean = q.lstrip("@").strip()
        if len(clean) < 3:
            return False, clean, "invalid_username_short"
        if not re.match(r"^[a-zA-Z0-9_\.\-]+$", clean):
            return False, clean, "invalid_username_chars"
        if not any(c.isalnum() for c in clean):
            return False, clean, "invalid_username_chars"
        return True, clean, None

    # 2. Phone / Mobile / Telephone fields
    is_phone_field = any(k in f for k in ("phone", "mobile", "tel", "cell", "contact"))
    if is_phone_field:
        norm = normalize_digits(q)
        digits = re.sub(r"\D", "", norm)
        if len(digits) < 7:
            return False, norm, "invalid_phone_short"
        # If input has non-phone characters (e.g. letters)
        if re.search(r"[a-zA-Z\u0600-\u06FF]", norm):
            return False, norm, "invalid_phone_format"
        return True, digits if norm.startswith("0") or norm.startswith("+") else norm, None

    # 3. National Code / Melli Code fields
    is_national_code_field = any(k in f for k in ("national", "melli", "codemeli", "codemelli", "ssn"))
    if is_national_code_field:
        norm = normalize_digits(q)
        digits = re.sub(r"\D", "", norm)
        if len(digits) < 6:
            return False, norm, "invalid_national_code_short"
        if re.search(r"[a-zA-Z\u0600-\u06FF]", norm):
            return False, norm, "invalid_national_code_format"
        return True, digits, None

    # 4. Bank Account / Card / IBAN fields
    is_bank_field = any(k in f for k in ("card", "pan", "account", "shaba", "iban", "bank"))
    if is_bank_field:
        norm = normalize_digits(q)
        digits = re.sub(r"\D", "", norm)
        if "iban" in f or "shaba" in f:
            if len(digits) < 8:
                return False, norm, "invalid_bank_short"
        else:
            if len(digits) < 6:
                return False, norm, "invalid_bank_short"
        return True, norm, None

    # 5. Email fields
    is_email_field = any(k in f for k in ("email", "mail"))
    if is_email_field:
        clean = q.lower().strip()
        if len(clean) < 4:
            return False, clean, "invalid_email_short"
        if "@" in clean:
            parts = clean.split("@")
            if len(parts) != 2 or not parts[0] or not parts[1] or "." not in parts[1]:
                return False, clean, "invalid_email_format"
        return True, clean, None

    # 6. Name / Family / Full Name fields
    is_name_field = any(k in f for k in ("name", "family", "fname", "lname")) and not is_username_field
    if is_name_field:
        clean = q.strip()
        if len(clean) < 2:
            return False, clean, "invalid_name_short"
        if not any(c.isalnum() for c in clean):
            return False, clean, "invalid_name_format"
        return True, clean, None

    # 7. Generic search (all fields or unclassified column)
    norm = normalize_digits(q)
    if len(norm) < 2:
        return False, norm, "query_too_short"
    if not any(c.isalnum() for c in norm):
        return False, norm, "query_invalid_symbols"

    return True, norm, None


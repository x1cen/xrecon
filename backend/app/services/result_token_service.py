"""
Result Token Service — generates short-lived obfuscated tokens that link
a pending search result payload to the Kurigram result bot.

Telegram deep-link (?start=PARAM) strictly enforces a maximum length of 64 chars.
We generate a compact, cryptographically secure 16-char token stored in Redis
with the full payload JSON and TTL = 1800s (30 minutes).
"""
import json
import logging
import secrets
import time
from typing import Optional, Dict, Any

from app.bot.service import _store_get, _store_set, _store_del

logger = logging.getLogger("xrecon.result_token")

_TOKEN_TTL = 600  # 10 minutes cache TTL


def generate_result_token(
    user_id: int,
    dataset_id: str,
    field: str,
    query: str,
    page: int,
    total_pages: int,
    total_count: int,
    records: list,
    ds_title: str,
    took_ms: float,
    cost: int,
    coins: int,
    lang: str,
    display_cols: Optional[list] = None,
    aliases: Optional[dict] = None,
    has_more: bool = False,
    viewed_pages: Optional[list] = None,
    ttl_sec: Optional[int] = None,
    max_batch: int = 15,
) -> str:
    """
    Encode all result data into a Redis-backed token.
    Returns a compact 16-char hex token (safe for Telegram deep-link 64-char parameter limit).
    """
    token = secrets.token_hex(8)  # 16 alphanumeric characters
    ttl = int(ttl_sec) if ttl_sec and ttl_sec > 0 else _TOKEN_TTL

    payload = {
        "aliases": aliases or {},
        "user_id": user_id,
        "dataset_id": dataset_id,
        "field": field,
        "query": query,
        "page": page,
        "total_pages": total_pages,
        "total_count": total_count,
        "records": records,
        "has_more": bool(has_more),
        "viewed_pages": viewed_pages or [page],
        "ds_title": ds_title,
        "took_ms": took_ms,
        "cost": cost,
        "coins": coins,
        "lang": lang,
        "display_cols": display_cols or [],
        "cache_ttl_sec": ttl,
        "max_batch": max_batch,
        "created_at": int(time.time()),
    }
    _store_set(f"bot:result_token:{token}", json.dumps(payload), ex=ttl)
    return token


def update_result_token_payload(token: str, payload: Dict[str, Any]) -> bool:
    """Save updated payload (e.g. appended cached records) in Redis and refresh configured TTL."""
    try:
        ttl = int(payload.get("cache_ttl_sec") or _TOKEN_TTL)
        _store_set(f"bot:result_token:{token}", json.dumps(payload), ex=ttl)
        return True
    except Exception as e:
        logger.error(f"Failed to update result token {token}: {e}")
        return False


def resolve_result_token(token: str) -> Optional[Dict[str, Any]]:
    """
    Retrieve payload for a token. Returns None if missing / expired.
    Does NOT delete the token so the user can paginate.
    """
    raw = _store_get(f"bot:result_token:{token}")
    if not raw:
        return None
    try:
        return json.loads(raw)
    except Exception:
        return None


def update_result_token_page(token: str, new_page: int) -> bool:
    """Update the page number stored in a result token (for pagination)."""
    raw = _store_get(f"bot:result_token:{token}")
    if not raw:
        return False
    try:
        payload = json.loads(raw)
        payload["page"] = new_page
        _store_set(f"bot:result_token:{token}", json.dumps(payload), ex=_TOKEN_TTL)
        return True
    except Exception:
        return False


def delete_result_token(token: str) -> None:
    _store_del(f"bot:result_token:{token}")

"""
Redis-backed state, rate limiting, and captcha session manager for XRecon Bot.
Uses Redis for sub-millisecond response times with fallback in-memory cache.
"""
import json
import secrets
import time
from typing import Dict, Any, List, Optional, Tuple
from app.services.redis_service import get_redis_client

# In-memory fallback if Redis is temporarily unreachable
_in_mem_bot_store: Dict[str, Tuple[float, str]] = {}


def _store_get(key: str) -> Optional[str]:
    client = get_redis_client()
    if client:
        try:
            val = client.get(key)
            if val is not None:
                return val.decode("utf-8") if isinstance(val, bytes) else str(val)
        except Exception:
            pass
    cached = _in_mem_bot_store.get(key)
    if cached:
        exp, val = cached
        if exp == 0 or time.time() < exp:
            return val
        del _in_mem_bot_store[key]
    return None


def _store_set(key: str, val: str, ex: int = 0) -> None:
    client = get_redis_client()
    if client:
        try:
            if ex > 0:
                client.setex(key, ex, val)
            else:
                client.set(key, val)
            return
        except Exception:
            pass
    exp_ts = (time.time() + ex) if ex > 0 else 0
    _in_mem_bot_store[key] = (exp_ts, val)


def _store_del(key: str) -> None:
    client = get_redis_client()
    if client:
        try:
            client.delete(key)
        except Exception:
            pass
    _in_mem_bot_store.pop(key, None)


PENALTY_TIERS_SECONDS: List[int] = [
    5 * 60,       # 1st penalty: 5 minutes
    10 * 60,      # 2nd penalty: 10 minutes
    30 * 60,      # 3rd penalty: 30 minutes
    60 * 60,      # 4th penalty: 1 hour
    12 * 3600,    # 5th penalty: 12 hours
    24 * 3600,    # 6th+ penalty: 24 hours (remains at 24h until reset)
]


def format_duration(seconds: int, lang: str = "fa") -> str:
    """Format duration in human-readable bilingual form."""
    if seconds >= 3600:
        hours = seconds // 3600
        mins = (seconds % 3600) // 60
        if lang == "fa":
            return f"{hours} ساعت" + (f" و {mins} دقیقه" if mins else "")
        return f"{hours} hour(s)" + (f" and {mins} min" if mins else "")
    elif seconds >= 60:
        mins = seconds // 60
        secs = seconds % 60
        if lang == "fa":
            return f"{mins} دقیقه" + (f" و {secs} ثانیه" if secs else "")
        return f"{mins} min" + (f" and {secs} sec" if secs else "")
    else:
        if lang == "fa":
            return f"{seconds} ثانیه"
        return f"{seconds} sec"


def _clean_alert_text(text: str) -> str:
    """Strip markdown markers and truncate text so it is safe for Telegram answerCallbackQuery alerts."""
    cleaned = text.replace("**", "").replace("`", "").replace("__", "")
    return cleaned[:190]


class BotStateService:
    @staticmethod
    def get_user_lang(user_id: int) -> str:
        """Get user selected language ('fa' or 'en', default 'fa')."""
        key = f"bot:lang:{user_id}"
        val = _store_get(key)
        return val if val in ("fa", "en") else "fa"

    @staticmethod
    def set_user_lang(user_id: int, lang: str) -> None:
        """Save user language preference in Redis (persists for 30 days)."""
        key = f"bot:lang:{user_id}"
        _store_set(key, lang, ex=30 * 86400)

    @staticmethod
    def is_user_banned(user_id: int) -> Tuple[bool, int]:
        """
        Check if user is currently banned from captcha failures.
        Returns (is_banned, remaining_seconds).
        """
        key = f"bot:ban:{user_id}"
        until_str = _store_get(key)
        if not until_str:
            return False, 0
        try:
            until_ts = float(until_str)
            now = time.time()
            remaining = int(until_ts - now)
            if remaining > 0:
                return True, remaining
        except Exception:
            pass
        return False, 0

    @staticmethod
    def record_captcha_failure(user_id: int) -> Tuple[bool, int, int]:
        """
        Record a wrong captcha attempt.
        Returns (is_now_banned, fail_count, ban_duration_seconds).
        If user fails 3 times, applies progressive ban (5m -> 10m -> 30m -> 1h -> 12h -> 24h).
        """
        fails_key = f"bot:fails:{user_id}"
        tier_key = f"bot:tier:{user_id}"

        fails_raw = _store_get(fails_key)
        fails = int(fails_raw) if fails_raw else 0
        fails += 1
        _store_set(fails_key, str(fails), ex=86400)

        if fails >= 3:
            # Apply progressive ban
            tier_raw = _store_get(tier_key)
            current_tier = int(tier_raw) if tier_raw else 0

            tier_idx = min(current_tier, len(PENALTY_TIERS_SECONDS) - 1)
            duration_sec = PENALTY_TIERS_SECONDS[tier_idx]
            ban_until = time.time() + duration_sec

            # Set ban key with TTL matching the duration
            ban_key = f"bot:ban:{user_id}"
            _store_set(ban_key, str(ban_until), ex=duration_sec)

            # Advance tier for next time (stays at 24h max tier)
            next_tier = min(current_tier + 1, len(PENALTY_TIERS_SECONDS) - 1)
            _store_set(tier_key, str(next_tier), ex=7 * 86400)

            # Reset fail counter
            _store_del(fails_key)

            return True, fails, duration_sec

        return False, fails, 0

    @staticmethod
    def reset_user_penalties(user_id: int) -> None:
        """Reset failed attempts and tier progression when user correctly solves captcha."""
        _store_del(f"bot:fails:{user_id}")
        _store_del(f"bot:tier:{user_id}")
        _store_del(f"bot:ban:{user_id}")

    # ================= CAPTCHA SESSION STORAGE =================

    @staticmethod
    def create_captcha_session(
        user_id: int,
        targets: List[str],
        all_12: List[str],
        dataset_id: Optional[str] = None,
        field: Optional[str] = None,
        query: Optional[str] = None,
        action: str = "search",
    ) -> str:
        """Store new captcha session in Redis with 5-minute TTL."""
        token = secrets.token_hex(6)
        session_data = {
            "token": token,
            "user_id": user_id,
            "action": action,
            "dataset_id": dataset_id,
            "field": field,
            "query": query,
            "targets": targets,
            "selected": [],
            "all_12": all_12,
            "nonce": secrets.token_hex(4),
            "created_at": time.time(),
        }
        key = f"bot:captcha:{token}"
        _store_set(key, json.dumps(session_data), ex=300)
        return token

    @staticmethod
    def get_captcha_session(token: str) -> Optional[Dict[str, Any]]:
        """Retrieve captcha session from Redis."""
        key = f"bot:captcha:{token}"
        raw = _store_get(key)
        if not raw:
            return None
        try:
            return json.loads(raw)
        except Exception:
            return None

    @staticmethod
    def update_captcha_session(token: str, session: Dict[str, Any]) -> None:
        """Update captcha session in Redis (refreshes nonce and selection)."""
        key = f"bot:captcha:{token}"
        session["nonce"] = secrets.token_hex(4)
        _store_set(key, json.dumps(session), ex=300)

    @staticmethod
    def delete_captcha_session(token: str) -> None:
        """Delete solved or expired captcha session."""
        _store_del(f"bot:captcha:{token}")

    # ================= USER SEARCH SELECTION STATE =================

    @staticmethod
    def set_user_selection(user_id: int, dataset_id: Optional[str] = None, field: Optional[str] = None) -> None:
        """Track which dataset and field user is currently interacting with."""
        key = f"bot:state:{user_id}"
        state = {}
        raw = _store_get(key)
        if raw:
            try:
                state = json.loads(raw)
            except Exception:
                pass
        if dataset_id is not None:
            state["dataset_id"] = dataset_id
        if field is not None:
            state["field"] = field
        _store_set(key, json.dumps(state), ex=3600)

    @staticmethod
    def get_user_selection(user_id: int) -> Dict[str, Any]:
        """Get user's current dataset/field selection."""
        key = f"bot:state:{user_id}"
        raw = _store_get(key)
        if not raw:
            return {}
        try:
            return json.loads(raw)
        except Exception:
            return {}

    @staticmethod
    def clear_user_selection(user_id: int) -> None:
        """Clear user's search selection."""
        _store_del(f"bot:state:{user_id}")

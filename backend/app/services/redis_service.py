import json
import logging
import time
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List, Tuple

try:
    import redis
except ImportError:
    redis = None

from app.config import settings

logger = logging.getLogger("xrecon.redis")

_redis_client = None
_redis_dead_until = 0.0  # circuit-breaker: skip reconnect attempts for a short window after failure
_in_memory_logs: Dict[str, List[Dict[str, Any]]] = {}
_in_memory_auth_cache: Dict[str, Tuple[float, Dict[str, Any]]] = {}
_in_memory_rl: Dict[str, int] = {}

# Cap the in-memory fallback structures so a Redis outage can never turn into
# an unbounded memory leak under high traffic.
_MAX_IN_MEMORY_TOKENS = 2000
_MAX_IN_MEMORY_RL_KEYS = 20000


_active_redis_host = None


def _get_host_candidates():
    candidates = [settings.REDIS_HOST]
    for fallback in ["172.20.0.1", "172.17.0.1", "host.docker.internal", "localhost"]:
        if fallback not in candidates:
            candidates.append(fallback)
    return candidates


def get_redis_client():
    """
    Get or create a singleton Redis client backed by a connection pool.
    Tests candidate hosts (configured host + container bridge gateway) to ensure
    seamless connectivity whether running natively or inside Docker.
    """
    global _redis_client, _redis_dead_until, _active_redis_host
    if redis is None:
        return None

    now = time.time()
    if _redis_client is None:
        if now < _redis_dead_until:
            return None

        candidates = [_active_redis_host] if _active_redis_host else _get_host_candidates()
        connected = False

        for h in candidates:
            if not h:
                continue
            try:
                pool = redis.ConnectionPool(
                    host=h,
                    port=settings.REDIS_PORT,
                    db=settings.REDIS_DB,
                    decode_responses=True,
                    socket_timeout=1.0,
                    socket_connect_timeout=1.0,
                    max_connections=64,
                    health_check_interval=30,
                )
                client = redis.Redis(connection_pool=pool)
                client.ping()
                _redis_client = client
                _active_redis_host = h
                connected = True
                logger.info(f"Connected to Redis at {h}:{settings.REDIS_PORT} (pooled, max=64)")
                break
            except Exception:
                continue

        if not connected:
            logger.warning("Redis unavailable on all candidates; falling back to in-memory mode for 15s")
            _redis_client = None
            _redis_dead_until = now + 15
    return _redis_client


def _mark_redis_dead():
    """Called on a hard connection error mid-operation to trip the circuit breaker."""
    global _redis_client, _redis_dead_until
    _redis_client = None
    _redis_dead_until = time.time() + 15


def is_redis_available() -> bool:
    client = get_redis_client()
    if client is None:
        return False
    try:
        return bool(client.ping())
    except Exception:
        _mark_redis_dead()
        return False


def _prune_in_memory(d: dict, max_size: int):
    """Evict oldest-inserted entries once a fallback dict grows past its cap."""
    if len(d) > max_size:
        for k in list(d.keys())[: len(d) - max_size]:
            d.pop(k, None)


# ==============================================================================
# 1. 24-Hour Ring Buffer: Exactly Last 100 Search Queries per Token
# ==============================================================================

def log_search_query_cache(token_uuid: str, entry: Dict[str, Any]):
    """
    Log search query:
    - Exactly max 100 entries per token.
    - Kept for 24 hours.
    """
    client = get_redis_client()
    if client:
        try:
            key = f"xrecon:searches:{token_uuid}"
            payload = json.dumps(entry)
            pipe = client.pipeline()
            pipe.lpush(key, payload)
            pipe.ltrim(key, 0, 99)  # Keep only the last 100 searches
            pipe.expire(key, 86400)  # 24 hours TTL
            pipe.execute()
            return
        except Exception as e:
            logger.warning(f"Error logging search query to Redis: {e}")
            _mark_redis_dead()

    # In-memory fallback (bounded to avoid unbounded growth during an outage)
    if token_uuid not in _in_memory_logs:
        _prune_in_memory(_in_memory_logs, _MAX_IN_MEMORY_TOKENS - 1)
        _in_memory_logs[token_uuid] = []
    _in_memory_logs[token_uuid].insert(0, entry)
    if len(_in_memory_logs[token_uuid]) > 100:
        _in_memory_logs[token_uuid] = _in_memory_logs[token_uuid][:100]


def get_cached_search_logs(token_uuid: str, limit: int = 100) -> List[Dict[str, Any]]:
    """Retrieve up to 100 recent searches (within 24h retention)."""
    client = get_redis_client()
    if client:
        try:
            key = f"xrecon:searches:{token_uuid}"
            raw_items = client.lrange(key, 0, min(limit - 1, 99))
            results = []
            for item in raw_items:
                try:
                    results.append(json.loads(item))
                except Exception:
                    pass
            return results
        except Exception as e:
            logger.warning(f"Error fetching cached search logs from Redis: {e}")
            _mark_redis_dead()

    # In-memory fallback
    now = datetime.utcnow()
    logs = _in_memory_logs.get(token_uuid, [])
    valid = []
    for s in logs:
        ts_str = s.get("timestamp")
        if ts_str:
            try:
                dt = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
                if now - dt.replace(tzinfo=None) <= timedelta(hours=24):
                    valid.append(s)
            except Exception:
                valid.append(s)
    return valid[:limit]


# ==============================================================================
# 2. Rate Limiting Fast In-Memory Counters
# ==============================================================================

def incr_rate_limits(token_id: int) -> Tuple[int, int, int]:
    """Atomically increment hour, day, and week counters with auto-expiry."""
    client = get_redis_client()
    if client:
        try:
            now = int(time.time())
            hour_slot = now // 3600
            day_slot = now // 86400
            week_slot = now // 604800

            k_hour = f"xrecon:rl:{token_id}:h:{hour_slot}"
            k_day = f"xrecon:rl:{token_id}:d:{day_slot}"
            k_week = f"xrecon:rl:{token_id}:w:{week_slot}"

            pipe = client.pipeline()
            pipe.incr(k_hour)
            pipe.expire(k_hour, 3600 * 2)
            pipe.incr(k_day)
            pipe.expire(k_day, 86400 * 2)
            pipe.incr(k_week)
            pipe.expire(k_week, 604800 * 2)
            res = pipe.execute()
            return res[0], res[2], res[4]
        except Exception as e:
            logger.warning(f"Redis rate limit increment error: {e}")
            _mark_redis_dead()

    now = int(time.time())
    k_h = f"{token_id}:h:{now // 3600}"
    k_d = f"{token_id}:d:{now // 86400}"
    k_w = f"{token_id}:w:{now // 604800}"
    if len(_in_memory_rl) > _MAX_IN_MEMORY_RL_KEYS:
        _prune_in_memory(_in_memory_rl, _MAX_IN_MEMORY_RL_KEYS // 2)
    _in_memory_rl[k_h] = _in_memory_rl.get(k_h, 0) + 1
    _in_memory_rl[k_d] = _in_memory_rl.get(k_d, 0) + 1
    _in_memory_rl[k_w] = _in_memory_rl.get(k_w, 0) + 1
    return _in_memory_rl[k_h], _in_memory_rl[k_d], _in_memory_rl[k_w]


def get_cached_rate_limits(token_id: int) -> Optional[Tuple[int, int, int]]:
    """Get current hour, day, and week usage counts."""
    client = get_redis_client()
    if client:
        try:
            now = int(time.time())
            hour_slot = now // 3600
            day_slot = now // 86400
            week_slot = now // 604800

            k_hour = f"xrecon:rl:{token_id}:h:{hour_slot}"
            k_day = f"xrecon:rl:{token_id}:d:{day_slot}"
            k_week = f"xrecon:rl:{token_id}:w:{week_slot}"

            mres = client.mget(k_hour, k_day, k_week)
            h = int(mres[0]) if mres[0] else 0
            d = int(mres[1]) if mres[1] else 0
            w = int(mres[2]) if mres[2] else 0
            return h, d, w
        except Exception as e:
            logger.warning(f"Redis get rate limits error: {e}")
            _mark_redis_dead()

    now = int(time.time())
    k_h = f"{token_id}:h:{now // 3600}"
    k_d = f"{token_id}:d:{now // 86400}"
    k_w = f"{token_id}:w:{now // 604800}"
    if k_h in _in_memory_rl or k_d in _in_memory_rl or k_w in _in_memory_rl:
        return _in_memory_rl.get(k_h, 0), _in_memory_rl.get(k_d, 0), _in_memory_rl.get(k_w, 0)
    return None


# ==============================================================================
# 3. Fast Token Verification Cache
# ==============================================================================

def cache_token_auth(token_uuid: str, key_hash: str, token_dict: Dict[str, Any], ttl_sec: int = 300):
    """Cache authenticated token info for 5 minutes."""
    client = get_redis_client()
    if client:
        try:
            key = f"xrecon:auth:{token_uuid}:{key_hash}"
            client.setex(key, ttl_sec, json.dumps(token_dict))
            return
        except Exception:
            _mark_redis_dead()

    if len(_in_memory_auth_cache) > _MAX_IN_MEMORY_TOKENS:
        _prune_in_memory(_in_memory_auth_cache, _MAX_IN_MEMORY_TOKENS // 2)
    _in_memory_auth_cache[f"{token_uuid}:{key_hash}"] = (time.time() + ttl_sec, token_dict)


def get_cached_token_auth(token_uuid: str, key_hash: str) -> Optional[Dict[str, Any]]:
    """Retrieve cached authenticated token info."""
    client = get_redis_client()
    if client:
        try:
            key = f"xrecon:auth:{token_uuid}:{key_hash}"
            data = client.get(key)
            return json.loads(data) if data else None
        except Exception:
            pass

    cached = _in_memory_auth_cache.get(f"{token_uuid}:{key_hash}")
    if cached:
        exp, data = cached
        if time.time() < exp:
            return data
        else:
            del _in_memory_auth_cache[f"{token_uuid}:{key_hash}"]
    return None


def invalidate_token_cache(token_uuid: str):
    """Invalidate all cached keys for a token when edited or deleted."""
    client = get_redis_client()
    if client:
        try:
            # SCAN instead of KEYS — KEYS blocks the whole server (O(N)).
            keys = list(client.scan_iter(match=f"xrecon:auth:{token_uuid}:*", count=200))
            if keys:
                client.delete(*keys)
        except Exception:
            pass

    to_del = [k for k in _in_memory_auth_cache if k.startswith(f"{token_uuid}:")]
    for k in to_del:
        _in_memory_auth_cache.pop(k, None)


# ==============================================================================
# 4. Atomic pre-execution rate limiting (search hot path)
# ==============================================================================

def check_rate_limit_atomic(
    token_id: int,
    limit_hourly: int = 0,
    limit_daily: int = 0,
    limit_weekly: int = 0,
) -> Tuple[bool, str, Dict[str, int]]:
    """
    Atomically reserve one request slot BEFORE executing a search.

    Returns (allowed, period, counts). When a limit is exceeded the reservation
    is rolled back so a rejected burst doesn't consume quota. Uses a single
    MULTI pipeline of INCR+EXPIRE — no read/act race like the old
    count-after-response approach.

    When Redis is unavailable this returns allowed=True (soft fail-open); the
    response-time usage accounting still records the request for reporting.
    """
    client = get_redis_client()
    if client is None:
        return True, "", {}

    try:
        now = int(time.time())
        slots = {
            "hour": (f"xrecon:rl:{token_id}:h:{now // 3600}", 3600 * 2, limit_hourly),
            "day": (f"xrecon:rl:{token_id}:d:{now // 86400}", 86400 * 2, limit_daily),
            "week": (f"xrecon:rl:{token_id}:w:{now // 604800}", 604800 * 2, limit_weekly),
        }
        pipe = client.pipeline()
        keys = []
        for period, (key, ttl, _lim) in slots.items():
            pipe.incr(key)
            pipe.expire(key, ttl)
            keys.append((period, key))
        res = pipe.execute()

        counts: Dict[str, int] = {}
        for i, (period, key) in enumerate(keys):
            counts[period] = int(res[i * 2])

        # Exceeded? Roll back all increments and report the first exceeded window.
        for period, (_key, _ttl, lim) in slots.items():
            if lim and lim > 0 and counts[period] > lim:
                undo = client.pipeline()
                for _p, key in keys:
                    undo.decr(key)
                undo.execute()
                return False, period, counts
        return True, "", counts
    except Exception as e:
        logger.warning(f"Atomic rate limit check failed (fail-open): {e}")
        _mark_redis_dead()
        return True, "", {}


# ==============================================================================
# 5. Login throttling (brute-force protection)
# ==============================================================================

def check_login_throttle(identifier: str, max_attempts: int, window_sec: int, lockout_sec: int) -> Tuple[bool, int]:
    """
    Fixed-window failure counter + lockout for login attempts.

    Returns (allowed, retry_after_seconds). identifier must be pre-normalized
    (e.g. "ip:1.2.3.4:user:admin").
    """
    key = f"xrecon:loginfail:{identifier}"
    client = get_redis_client()
    if client:
        try:
            data = client.hgetall(key)
            fails = int(data.get("fails", 0))
            locked_until = int(data.get("locked_until", 0))
            now = int(time.time())
            if locked_until and now < locked_until:
                return False, locked_until - now
            if fails >= max_attempts:
                # Lockout triggered on the request that crossed the threshold.
                client.hset(key, "locked_until", now + lockout_sec)
                client.expire(key, lockout_sec + window_sec)
                return False, lockout_sec
            return True, 0
        except Exception as e:
            logger.warning(f"Login throttle check failed (fail-open): {e}")
            return True, 0

    # In-memory fallback
    now = int(time.time())
    entry = _in_memory_rl.get(f"login:{identifier}")
    if isinstance(entry, dict):
        if entry.get("locked_until", 0) > now:
            return False, entry["locked_until"] - now
        if entry.get("fails", 0) >= max_attempts:
            entry["locked_until"] = now + lockout_sec
            return False, lockout_sec
    return True, 0


def record_login_failure(identifier: str, window_sec: int) -> int:
    """Increment the failure counter; returns the current failure count."""
    key = f"xrecon:loginfail:{identifier}"
    client = get_redis_client()
    if client:
        try:
            fails = client.hincrby(key, "fails", 1)
            client.expire(key, window_sec * 2)
            return int(fails)
        except Exception:
            pass

    ikey = f"login:{identifier}"
    now = int(time.time())
    entry = _in_memory_rl.get(ikey)
    if not isinstance(entry, dict):
        entry = {"fails": 0, "window_start": now, "locked_until": 0}
        _in_memory_rl[ikey] = entry
    if now - entry.get("window_start", now) > window_sec:
        entry["fails"] = 0
        entry["window_start"] = now
    entry["fails"] = entry.get("fails", 0) + 1
    return entry["fails"]


def reset_login_failures(identifier: str) -> None:
    client = get_redis_client()
    key = f"xrecon:loginfail:{identifier}"
    if client:
        try:
            client.delete(key)
        except Exception:
            pass
    _in_memory_rl.pop(f"login:{identifier}", None)


# ==============================================================================
# 6. Bot runtime event counters (admin dashboard health panel)
# ==============================================================================

_BOT_EVENT_KEYS = [
    "messages_received",
    "searches_served",
    "search_errors",
    "captcha_challenges",
    "captcha_failures",
    "coins_spent",
    "gift_codes_redeemed",
    "forced_join_blocks",
    "bans_applied",
    "bot_errors",
]


def incr_bot_event(event: str, amount: int = 1) -> None:
    """Increment a rolling 24h bot event counter (best effort)."""
    if event not in _BOT_EVENT_KEYS:
        return
    client = get_redis_client()
    try:
        if client:
            key = f"xrecon:botevents:{event}"
            pipe = client.pipeline()
            pipe.incrby(key, amount)
            pipe.expire(key, 86400)
            pipe.execute()
            return
    except Exception:
        pass
    ikey = f"botevent:{event}"
    _in_memory_rl[ikey] = _in_memory_rl.get(ikey, 0) + amount


def get_bot_event_counts() -> Dict[str, int]:
    """Read all rolling 24h bot event counters (0 when unknown)."""
    counts = {event: 0 for event in _BOT_EVENT_KEYS}
    client = get_redis_client()
    if client:
        try:
            values = client.mget([f"xrecon:botevents:{e}" for e in _BOT_EVENT_KEYS])
            for event, v in zip(_BOT_EVENT_KEYS, values):
                counts[event] = int(v) if v else 0
            return counts
        except Exception:
            pass
    for event in _BOT_EVENT_KEYS:
        counts[event] = int(_in_memory_rl.get(f"botevent:{event}", 0))
    return counts


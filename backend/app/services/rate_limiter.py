import datetime
import logging
from typing import Tuple, Dict, Any
from fastapi import HTTPException, status
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models import ApiToken, TokenUsageLog
from app.services.token_service import get_token_usage_stats
from app.services.redis_service import log_search_query_cache, incr_rate_limits
from app.db.session import AsyncSessionLocal

logger = logging.getLogger("xrecon.rate_limiter")


async def check_and_enforce_rate_limits(
    db: AsyncSession, token: ApiToken
) -> Dict[str, str]:
    """
    Check if the token has exceeded hourly, daily, or weekly limits.
    Returns rate limit headers to attach to the response.
    Raises HTTPException(429) if limits are exceeded.
    """
    hourly_used, daily_used, weekly_used = await get_token_usage_stats(db, token.id)

    headers = {}

    # Check Hourly Limit
    if token.rate_limit_hourly and token.rate_limit_hourly > 0:
        remaining_hourly = max(0, token.rate_limit_hourly - hourly_used)
        headers["X-RateLimit-Limit-Hour"] = str(token.rate_limit_hourly)
        headers["X-RateLimit-Remaining-Hour"] = str(remaining_hourly)
        if hourly_used >= token.rate_limit_hourly:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail={
                    "error": "RATE_LIMIT_EXCEEDED",
                    "period": "hour",
                    "limit": token.rate_limit_hourly,
                    "used": hourly_used,
                    "message": f"Hourly rate limit of {token.rate_limit_hourly} requests exceeded. Please wait before retrying.",
                },
                headers=headers,
            )

    # Check Daily Limit
    if token.rate_limit_daily and token.rate_limit_daily > 0:
        remaining_daily = max(0, token.rate_limit_daily - daily_used)
        headers["X-RateLimit-Limit-Day"] = str(token.rate_limit_daily)
        headers["X-RateLimit-Remaining-Day"] = str(remaining_daily)
        if daily_used >= token.rate_limit_daily:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail={
                    "error": "RATE_LIMIT_EXCEEDED",
                    "period": "day",
                    "limit": token.rate_limit_daily,
                    "used": daily_used,
                    "message": f"Daily rate limit of {token.rate_limit_daily} requests exceeded.",
                },
                headers=headers,
            )

    # Check Weekly Limit
    if token.rate_limit_weekly and token.rate_limit_weekly > 0:
        remaining_weekly = max(0, token.rate_limit_weekly - weekly_used)
        headers["X-RateLimit-Limit-Week"] = str(token.rate_limit_weekly)
        headers["X-RateLimit-Remaining-Week"] = str(remaining_weekly)
        if weekly_used >= token.rate_limit_weekly:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail={
                    "error": "RATE_LIMIT_EXCEEDED",
                    "period": "week",
                    "limit": token.rate_limit_weekly,
                    "used": weekly_used,
                    "message": f"Weekly rate limit of {token.rate_limit_weekly} requests exceeded.",
                },
                headers=headers,
            )

    return headers


async def record_token_usage(
    db: AsyncSession,
    token: ApiToken,
    dataset_id: str,
    field: str | None,
    status_code: int,
    latency_ms: float,
    ip_address: str | None = None,
    query: str = "",
    match_type: str = "contains",
):
    """
    Record an API request in token usage logs:
    1. Persists usage row in PostgreSQL.
    2. Atomically increments Redis rate limit counters.
    3. Caches query in Redis ring buffer (up to 100 queries, 24h retention).

    NOTE: prefer `record_token_usage_background` from request handlers — this
    coroutine performs a blocking Postgres INSERT + COMMIT and awaiting it
    directly adds needless latency to the client-facing response for every
    single search request. It's kept here for direct/test use.
    """
    now = datetime.datetime.utcnow()
    log = TokenUsageLog(
        token_id=token.id,
        timestamp=now,
        dataset_id=dataset_id,
        field=field,
        status_code=status_code,
        latency_ms=latency_ms,
        ip_address=ip_address,
    )
    db.add(log)
    token.total_requests = (token.total_requests or 0) + 1
    token.last_used_at = now
    await db.commit()

    # Redis fast counters and 24h 100-search query log
    try:
        incr_rate_limits(token.id)
        log_search_query_cache(
            token.token_uuid,
            {
                "query": query or field or "search",
                "dataset_id": dataset_id,
                "field": field or "all",
                "match_type": match_type,
                "status_code": status_code,
                "latency_ms": latency_ms,
                "timestamp": now.isoformat(),
                "ip_address": ip_address,
            },
        )
    except Exception:
        pass


async def record_token_usage_background(
    token_id: int,
    token_uuid: str,
    dataset_id: str,
    field: str | None,
    status_code: int,
    latency_ms: float,
    ip_address: str | None = None,
    query: str = "",
    match_type: str = "contains",
    increment_counters: bool = True,
):
    """
    Same bookkeeping as `record_token_usage`, but designed to run as a FastAPI
    BackgroundTask *after* the HTTP response has already been sent to the
    client. It opens its own short-lived DB session (the request-scoped
    session is closed by the time this runs) so the client never waits on
    this Postgres write — critical for keeping search latency low under high
    concurrent request volume, since usage logging is not on the critical
    path of answering a search.

    When the atomic pre-execution limiter already reserved the request
    (`increment_counters=False`), Redis counters are not double-incremented.
    """
    now = datetime.datetime.utcnow()
    try:
        async with AsyncSessionLocal() as db:
            log = TokenUsageLog(
                token_id=token_id,
                timestamp=now,
                dataset_id=dataset_id,
                field=field,
                status_code=status_code,
                latency_ms=latency_ms,
                ip_address=ip_address,
            )
            db.add(log)
            await db.execute(
                update(ApiToken)
                .where(ApiToken.id == token_id)
                .values(
                    total_requests=ApiToken.total_requests + 1,
                    last_used_at=now,
                )
            )
            await db.commit()
    except Exception as e:
        logger.warning(f"Background usage log write failed for token {token_id}: {e}")

    # Redis fast counters and 24h 100-search query log (already non-blocking)
    try:
        if increment_counters:
            incr_rate_limits(token_id)
        log_search_query_cache(
            token_uuid,
            {
                "query": query or field or "search",
                "dataset_id": dataset_id,
                "field": field or "all",
                "match_type": match_type,
                "status_code": status_code,
                "latency_ms": latency_ms,
                "timestamp": now.isoformat(),
                "ip_address": ip_address,
            },
        )
    except Exception:
        pass

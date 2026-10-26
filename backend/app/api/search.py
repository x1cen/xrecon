import math
import logging
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query, status, Response, Request, BackgroundTasks
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db
from app.db.models import Dataset, ApiToken, User
from app.schemas.search import SearchRequest, SearchResponse
from app.services.clickhouse_service import search_clickhouse_async
from app.services.rate_limiter import (
    check_and_enforce_rate_limits,
    record_token_usage_background,
)
from app.services.redis_service import check_rate_limit_atomic
from app.services.dataset_cache import get_dataset_cached
from app.api.deps import get_search_api_token, get_current_active_user
from app.input_utils import validate_search_query

logger = logging.getLogger("xrecon.api.search")
router = APIRouter(tags=["Search Engine"])

_GENERIC_SEARCH_ERROR = "Search is temporarily unavailable. Please retry shortly."


def _limit_headers_from_atomic(response: Response, token: ApiToken, counts: dict) -> None:
    """Expose X-RateLimit-* headers from the atomic reservation counters."""
    mapping = [
        ("hour", "Hour", token.rate_limit_hourly),
        ("day", "Day", token.rate_limit_daily),
        ("week", "Week", token.rate_limit_weekly),
    ]
    for period, label, limit in mapping:
        if limit and limit > 0:
            used = counts.get(period, 0)
            response.headers[f"X-RateLimit-Limit-{label}"] = str(limit)
            response.headers[f"X-RateLimit-Remaining-{label}"] = str(max(0, limit - used))


async def _enforce_token_rate_limits(
    response: Response, token: ApiToken, db: AsyncSession
) -> None:
    """
    Two-layer rate limiting for the public search API:

    1. Atomic Redis INCR-then-check BEFORE executing the search — concurrent
       bursts can no longer share a pre-increment snapshot and overshoot limits.
       Exceeded reservations are rolled back.
    2. Legacy counter check as a fallback when Redis is unavailable (soft).
    """
    allowed, period, counts = check_rate_limit_atomic(
        token.id,
        limit_hourly=token.rate_limit_hourly or 0,
        limit_daily=token.rate_limit_daily or 0,
        limit_weekly=token.rate_limit_weekly or 0,
    )
    if counts:
        _limit_headers_from_atomic(response, token, counts)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "error": "RATE_LIMIT_EXCEEDED",
                "period": period,
                "message": f"Your {period}ly rate limit has been exceeded. Please retry later.",
            },
            headers={"Retry-After": "60"},
        )

    # Fallback enforcement (no-op when the atomic layer handled it — this only
    # runs its DB counting path when Redis counters were cold).
    if not counts:
        rate_headers = await check_and_enforce_rate_limits(db, token)
        for h_name, h_val in rate_headers.items():
            response.headers[h_name] = h_val


async def execute_search_flow(
    dataset_id: str,
    query: str,
    field: Optional[str],
    match_type: str,
    page: int,
    page_size: int,
    sort_by: Optional[str],
    sort_order: str,
    projected_columns: Optional[List[str]],
    db: AsyncSession,
) -> SearchResponse:
    """Validate dataset and execute search against ClickHouse."""
    # Find dataset — served from a short-lived Redis cache on the hot path so
    # a Postgres round-trip isn't required on every single search request.
    dataset = await get_dataset_cached(db, dataset_id)
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset '{dataset_id}' not found.",
        )

    if dataset["status"] != "ready":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Dataset '{dataset_id}' is not ready for search. Current status: {dataset['status']} ({dataset['progress_percent']}%).",
        )

    indexed_cols = dataset["indexed_columns"] or []
    if field and field not in indexed_cols:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Field '{field}' is not indexed for search. Available indexed fields: {indexed_cols}",
        )

    # Validate search query according to field rules (e.g. usernames, phone numbers, min length)
    is_valid, clean_query, err_key = validate_search_query(query, field)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid search query for field '{field or 'all'}': {err_key}",
        )
    query = clean_query

    # 1. Effective Sort By & Sort Order (defaulting to dataset's configured order_by)
    effective_sort_by = sort_by
    effective_sort_order = sort_order
    if not effective_sort_by and dataset["order_by_columns"]:
        effective_sort_by = dataset["order_by_columns"][0]
        effective_sort_order = dataset["order_by_direction"] or "asc"

    # 2. Effective Projected Columns (defaulting to dataset's configured display_columns)
    available_cols = [c["name"] for c in (dataset["schema_info"] or [])]
    effective_projected = projected_columns
    if not effective_projected and dataset["display_columns"]:
        effective_projected = [c for c in dataset["display_columns"] if c in available_cols]

    try:
        # Non-blocking: the actual ClickHouse network call runs in a worker
        # thread so this request doesn't stall the event loop for others.
        total, results, took_ms = await search_clickhouse_async(
            table_name=dataset["clickhouse_table"],
            indexed_columns=indexed_cols,
            query=query,
            field=field,
            match_type=match_type,
            page=page,
            page_size=page_size,
            sort_by=effective_sort_by,
            sort_order=effective_sort_order,
            projected_columns=effective_projected,
        )
    except Exception:
        # Log the internals server-side; never leak ClickHouse errors/versions
        # to public API callers.
        logger.exception(f"ClickHouse search failed for dataset '{dataset_id}'")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=_GENERIC_SEARCH_ERROR,
        )

    total_pages = math.ceil(total / page_size) if total > 0 else 0
    return_cols = effective_projected if effective_projected else available_cols

    return SearchResponse(
        dataset_id=dataset["dataset_id"],
        display_name=dataset["display_name"],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        took_ms=took_ms,
        indexed_columns=indexed_cols,
        columns=return_cols,
        results=results,
    )


# --- 1. Dashboard Playground Search (Must be defined before /{token_uuid}/search) ---
@router.post("/dashboard/search", response_model=SearchResponse)
async def dashboard_search(
    req: SearchRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Internal search endpoint for the Dashboard Search Playground."""
    return await execute_search_flow(
        dataset_id=req.dataset_id,
        query=req.query,
        field=req.field,
        match_type=req.match_type,
        page=req.page,
        page_size=req.page_size,
        sort_by=req.sort_by,
        sort_order=req.sort_order,
        projected_columns=req.columns,
        db=db,
    )


# --- 2. Public API with Token UUID in Path (GET) ---
@router.get("/{token_uuid}/search", response_model=SearchResponse)
async def search_api_get(
    token_uuid: str,
    response: Response,
    request: Request,
    background_tasks: BackgroundTasks,
    dataset_id: str = Query(..., description="ID of the dataset"),
    q: str = Query(..., min_length=1, max_length=300, description="Search term"),
    field: Optional[str] = Query(None, max_length=100, description="Specific indexed column"),
    match_type: str = Query("contains", pattern="^(contains|exact|prefix)$"),
    page: int = Query(1, ge=1, le=5000),
    page_size: int = Query(25, ge=1, le=1000),
    sort_by: Optional[str] = Query(None),
    sort_order: str = Query("asc", pattern="^(asc|desc|ASC|DESC)$"),
    columns: Optional[str] = Query(
        None, description="Comma-separated column names to return"
    ),
    token: ApiToken = Depends(get_search_api_token),
    db: AsyncSession = Depends(get_db),
):
    """
    Search API endpoint with Token UUID in the path.
    Enforces hourly, daily, and weekly rate limits (atomic pre-execution).
    """
    # 1. Check dataset permission for this token
    if token.allowed_datasets and dataset_id not in token.allowed_datasets:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Token is not authorized to search dataset '{dataset_id}'.",
        )

    # 2. Atomic rate limit reservation before any expensive work
    await _enforce_token_rate_limits(response, token, db)

    # 3. Parse projected columns
    projected = [c.strip() for c in columns.split(",") if c.strip()] if columns else None

    # 4. Execute search
    res = await execute_search_flow(
        dataset_id=dataset_id,
        query=q,
        field=field,
        match_type=match_type,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order,
        projected_columns=projected,
        db=db,
    )

    # 5. Record usage log AFTER the response is sent to the client — this is
    # bookkeeping, not part of what the caller is waiting on, so it must not
    # add latency to the search response itself under high request volume.
    # Redis counters were already incremented atomically pre-search.
    client_ip = request.client.host if request.client else None
    background_tasks.add_task(
        record_token_usage_background,
        token_id=token.id,
        token_uuid=token.token_uuid,
        dataset_id=dataset_id,
        field=field or "all",
        status_code=200,
        latency_ms=res.took_ms,
        ip_address=client_ip,
        query=q,
        match_type=match_type,
        increment_counters=False,
    )

    return res


# --- 2. Public API with Token UUID in Path (POST) ---
@router.post("/{token_uuid}/search", response_model=SearchResponse)
async def search_api_post(
    token_uuid: str,
    req: SearchRequest,
    response: Response,
    request: Request,
    background_tasks: BackgroundTasks,
    token: ApiToken = Depends(get_search_api_token),
    db: AsyncSession = Depends(get_db),
):
    """Search API endpoint with Token UUID in path via POST body."""
    if token.allowed_datasets and req.dataset_id not in token.allowed_datasets:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Token is not authorized to search dataset '{req.dataset_id}'.",
        )

    await _enforce_token_rate_limits(response, token, db)

    res = await execute_search_flow(
        dataset_id=req.dataset_id,
        query=req.query,
        field=req.field,
        match_type=req.match_type,
        page=req.page,
        page_size=req.page_size,
        sort_by=req.sort_by,
        sort_order=req.sort_order,
        projected_columns=req.columns,
        db=db,
    )

    client_ip = request.client.host if request.client else None
    background_tasks.add_task(
        record_token_usage_background,
        token_id=token.id,
        token_uuid=token.token_uuid,
        dataset_id=req.dataset_id,
        field=req.field or "all",
        status_code=200,
        latency_ms=res.took_ms,
        ip_address=client_ip,
        query=req.query,
        match_type=req.match_type,
        increment_counters=False,
    )

    return res

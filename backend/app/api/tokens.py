from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Request, Response, Query
from sqlalchemy import select, delete, update, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import get_db
from app.db.models import ApiToken, TokenUsageLog, User
from app.schemas.token import (
    CreateTokenRequest,
    UpdateTokenRequest,
    BulkTokenActionRequest,
    TokenResponse,
    TokenCreateResponse,
    TokenDetailResponse,
    TokenUsageDocResponse,
)
from app.services.token_service import (
    create_new_token,
    get_token_usage_stats,
    build_token_response,
    get_token_detail_analytics,
    regenerate_token_api_key,
    get_token_usage_doc,
    hash_api_key,
)
from app.services.redis_service import invalidate_token_cache
from app.api.deps import get_current_active_user, get_current_superuser
from app.input_utils import escape_like
from app.services.admin_log_service import record_admin_action
import logging

logger = logging.getLogger("xrecon.api.tokens")
from app.config import settings

router = APIRouter(prefix="/tokens", tags=["API Tokens"])


def resolve_public_api_base_url(request: Request) -> str:
    """
    Resolve the publicly reachable API base URL for cURL/search endpoint examples.
    Prefers the explicitly configured PUBLIC_API_BASE_URL (correct behind Docker/proxies,
    where request.base_url would otherwise leak the internal service hostname like
    'http://backend:8000'). Falls back to request.base_url only if unset.
    """
    if settings.PUBLIC_API_BASE_URL and settings.PUBLIC_API_BASE_URL.strip():
        return settings.PUBLIC_API_BASE_URL.strip().rstrip("/")
    return str(request.base_url).rstrip("/")


@router.post("", response_model=TokenCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_token(
    req: CreateTokenRequest,
    request: Request,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new API access token with UUID and secret API key.
    Includes hourly, daily, and weekly rate limit controls.
    """
    token, raw_key = await create_new_token(db, req)
    await record_admin_action(
        db,
        user_id=current_user.id,
        username=current_user.username,
        action="token.create",
        target_type="token",
        target_id=token.token_uuid,
        detail={"name": token.name, "unlimited": bool(req.unlimited_rate_limits)},
        ip_address=request.client.host if request.client else None,
    )

    base_url = resolve_public_api_base_url(request)
    sample_url = f"{base_url}/api/v1/{token.token_uuid}/search?dataset_id=DATASET_ID&q=SEARCH_TERM"
    curl_cmd = f'curl -X GET "{sample_url}" -H "X-API-Key: {raw_key}"'

    base_resp = build_token_response(token, 0, 0, 0, raw_api_key=raw_key)
    return TokenCreateResponse(
        **base_resp.model_dump(),
        sample_search_url=sample_url,
        sample_curl_command=curl_cmd,
    )


@router.get("", response_model=List[TokenResponse])
async def list_tokens(
    response: Response,
    limit: Optional[int] = Query(None, ge=1, le=1000),
    offset: Optional[int] = Query(0, ge=0),
    search: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """List API tokens with optional pagination, search, and memory-safe limits."""
    stmt = select(ApiToken)
    if is_active is not None:
        stmt = stmt.where(ApiToken.is_active == is_active)
    if search and search.strip():
        q = f"%{escape_like(search.strip())}%"
        stmt = stmt.where(
            ApiToken.name.ilike(q, escape="\\")
            | ApiToken.token_uuid.ilike(q, escape="\\")
            | ApiToken.api_key_prefix.ilike(q, escape="\\")
        )

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total_count = (await db.execute(count_stmt)).scalar() or 0
    response.headers["X-Total-Count"] = str(total_count)

    effective_limit = limit if limit is not None else 500
    stmt = stmt.order_by(ApiToken.created_at.desc()).limit(effective_limit).offset(offset or 0)

    tokens = (await db.execute(stmt)).scalars().all()

    response_list = []
    for t in tokens:
        h, d, w = await get_token_usage_stats(db, t.id)
        response_list.append(build_token_response(t, h, d, w))

    return response_list


@router.post("/bulk")
async def bulk_token_action(
    req: BulkTokenActionRequest,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """
    Perform bulk operations on multiple tokens at once:
    - activate: sets is_active=True for all specified tokens
    - deactivate: sets is_active=False for all specified tokens
    - delete: permanently deletes all specified tokens and invalidates their caches
    """
    if not req.token_ids:
        return {"success": True, "count": 0}

    # Fetch tokens to obtain UUIDs for cache invalidation
    result = await db.execute(
        select(ApiToken).where(ApiToken.id.in_(req.token_ids))
    )
    tokens = result.scalars().all()
    if not tokens:
        return {"success": True, "count": 0}

    if req.action == "activate":
        await db.execute(
            update(ApiToken)
            .where(ApiToken.id.in_(req.token_ids))
            .values(is_active=True)
        )
    elif req.action == "deactivate":
        await db.execute(
            update(ApiToken)
            .where(ApiToken.id.in_(req.token_ids))
            .values(is_active=False)
        )
        for t in tokens:
            invalidate_token_cache(t.token_uuid)
    elif req.action == "delete":
        for t in tokens:
            invalidate_token_cache(t.token_uuid)
            await db.delete(t)

    await db.commit()
    await record_admin_action(
        db,
        user_id=current_user.id,
        username=current_user.username,
        action=f"token.bulk_{req.action}",
        target_type="token",
        target_id=None,
        detail={"count": len(tokens)},
    )
    return {"success": True, "count": len(tokens), "action": req.action}


@router.get("/public/{token_uuid}/detail", response_model=TokenDetailResponse)
async def get_public_token_detail(
    token_uuid: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """
    Public client-facing detail endpoint:
    Allows the client / token owner to view their quota, remaining limits,
    graph data, and last 100 search logs (24h retention).
    """
    result = await db.execute(
        select(ApiToken).where(ApiToken.token_uuid == token_uuid)
    )
    token = result.scalar_one_or_none()
    if not token:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Token with this UUID was not found.",
        )

    base_url = resolve_public_api_base_url(request)
    return await get_token_detail_analytics(db, token, base_url)


@router.get("/public/{token_uuid}/usage", response_model=TokenUsageDocResponse)
async def get_public_token_usage_doc(
    token_uuid: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """
    Public documentation and quickstart guide for a specific token:
    Returns allowed datasets, code snippets (cURL, Python, JS), and integration details.
    """
    result = await db.execute(
        select(ApiToken).where(ApiToken.token_uuid == token_uuid)
    )
    token = result.scalar_one_or_none()
    if not token:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Token with this UUID was not found.",
        )

    base_url = resolve_public_api_base_url(request)
    return await get_token_usage_doc(db, token, base_url)


@router.get("/{token_id}/detail", response_model=TokenDetailResponse)
async def get_token_detail(
    token_id: int,
    request: Request,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """Get rich analytics, graph data, and last 100 searches for admin modal."""
    result = await db.execute(select(ApiToken).where(ApiToken.id == token_id))
    token = result.scalar_one_or_none()
    if not token:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Token not found",
        )

    base_url = resolve_public_api_base_url(request)
    return await get_token_detail_analytics(db, token, base_url)


@router.patch("/{token_id}", response_model=TokenResponse)
async def update_token(
    token_id: int,
    req: UpdateTokenRequest,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """Update token limits, API key, allowed datasets, or active status."""
    result = await db.execute(select(ApiToken).where(ApiToken.id == token_id))
    token = result.scalar_one_or_none()
    if not token:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Token not found",
        )

    if req.name is not None:
        token.name = req.name.strip()
    if req.is_active is not None:
        token.is_active = req.is_active
    if req.allowed_datasets is not None:
        token.allowed_datasets = req.allowed_datasets

    # Unlimited toggle
    if req.unlimited_rate_limits is True:
        token.rate_limit_hourly = 0
        token.rate_limit_daily = 0
        token.rate_limit_weekly = 0
    else:
        if req.rate_limit_hourly is not None:
            token.rate_limit_hourly = req.rate_limit_hourly
        if req.rate_limit_daily is not None:
            token.rate_limit_daily = req.rate_limit_daily
        if req.rate_limit_weekly is not None:
            token.rate_limit_weekly = req.rate_limit_weekly

    # Raw API key update — only the hash + prefix are persisted.
    if req.api_key is not None and req.api_key.strip():
        new_key = req.api_key.strip()
        token.api_key = None
        token.api_key_hash = hash_api_key(new_key)
        token.api_key_prefix = new_key[:12] + "..."

    if req.expires_at is not None:
        token.expires_at = req.expires_at

    await db.commit()
    await db.refresh(token)

    # Invalidate Redis auth cache
    invalidate_token_cache(token.token_uuid)

    await record_admin_action(
        db,
        user_id=current_user.id,
        username=current_user.username,
        action="token.update",
        target_type="token",
        target_id=token.token_uuid,
        detail={"name": token.name, "is_active": token.is_active},
    )

    h, d, w = await get_token_usage_stats(db, token.id)
    return build_token_response(token, h, d, w)


@router.post("/{token_id}/revoke-key", response_model=TokenResponse)
async def revoke_and_regenerate_key(
    token_id: int,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """
    Revoke the existing secret API key and immediately generate a fresh, secure key.
    Invalidates any active Redis cache so requests with the old key fail immediately.
    """
    try:
        token, new_key = await regenerate_token_api_key(db, token_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Token not found",
        )

    await record_admin_action(
        db,
        user_id=current_user.id,
        username=current_user.username,
        action="token.revoke_key",
        target_type="token",
        target_id=token.token_uuid,
    )

    h, d, w = await get_token_usage_stats(db, token.id)
    resp = build_token_response(token, h, d, w)
    resp.api_key = new_key
    return resp


@router.delete("/{token_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_token(
    token_id: int,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """Revoke and permanently delete an API token."""
    result = await db.execute(select(ApiToken).where(ApiToken.id == token_id))
    token = result.scalar_one_or_none()
    if not token:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Token not found",
        )

    await record_admin_action(
        db,
        user_id=current_user.id,
        username=current_user.username,
        action="token.delete",
        target_type="token",
        target_id=token.token_uuid,
        detail={"name": token.name},
    )
    invalidate_token_cache(token.token_uuid)
    await db.delete(token)
    await db.commit()
    return None


@router.get("/{token_id}/logs")
async def get_token_logs(
    token_id: int,
    limit: int = Query(100, ge=1, le=100),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """Get recent audit / usage logs for a specific token (up to 100)."""
    result = await db.execute(
        select(TokenUsageLog)
        .where(TokenUsageLog.token_id == token_id)
        .order_by(TokenUsageLog.timestamp.desc())
        .limit(limit)
    )
    logs = result.scalars().all()
    return logs

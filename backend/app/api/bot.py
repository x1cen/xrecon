"""
Bot settings API endpoints for XRecon Dashboard.
Allows admin to configure Telegram bot token, API ID, API hash,
enable/disable bot, manage dataset/field access, wallet coin economy,
and official Telegram Bot API forced-join channels.
"""
import datetime
import logging
from typing import Dict, Any, List, Optional
import httpx
from fastapi import APIRouter, Depends, HTTPException, status, Response, Query
from sqlalchemy import select, func, desc, or_, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings as app_settings
from app.db.session import get_db
from app.db.models import BotSettings, User, BotUser, GiftCode, GiftCodeRedemption
from app.api.deps import get_current_active_user, get_current_superuser
from app.input_utils import escape_like, is_allowed_http_endpoint
from app.services.admin_log_service import record_admin_action
from app.services.redis_service import get_bot_event_counts
from app.schemas.bot import (
    BotSettingsResponse,
    UpdateBotSettingsRequest,
    TestBotConnectionRequest,
    TestBotConnectionResponse,
    AddForcedJoinChannelRequest,
    AddForcedJoinChannelResponse,
    BotBroadcastRequest,
    BotBroadcastResponse,
    BotDirectMessageRequest,
    BotRuntimeStatsResponse,
    BotUserResponse,
    UpdateBotUserRequest,
    BulkBotUserActionRequest,
    GiftCodeCreateRequest,
    GiftCodeUpdateRequest,
    GiftCodeResponse,
    GiftCodeRedemptionResponse,
    BotActivityLogResponse,
)
from app.bot.bot_manager import BotManager
from app.bot.result_bot_manager import ResultBotManager
from app.bot.service import _store_set, _store_del
from app.services.forced_join_service import (
    get_bot_api_me,
    verify_and_fetch_channel_info,
    get_forced_join_stats,
    list_forced_join_logs,
)
from app.services.gift_code_service import (
    generate_random_code,
    list_gift_codes,
    get_gift_code_redemptions,
)
from app.services.bot_log_service import log_bot_activity, list_bot_activities

logger = logging.getLogger("xrecon.api.bot")
router = APIRouter(prefix="/bot", tags=["Telegram Bot"])

_BOT_TOKEN_SAMPLE = "123456:ABCdef"


def _mask_secret(value: Optional[str]) -> str:
    """Display-safe preview (last 4 chars) — raw secrets never leave the backend."""
    v = (value or "").strip()
    if not v:
        return ""
    return f"••••{v[-4:]}"


def _validate_telegram_endpoint(endpoint: str) -> str:
    """
    SSRF guard: admin-configurable Telegram API endpoints may only point at the
    configured allow-list (default: api.telegram.org).
    """
    ep = (endpoint or "").strip() or "https://api.telegram.org"
    if not is_allowed_http_endpoint(ep, app_settings.telegram_allowed_hosts()):
        raise HTTPException(
            status_code=400,
            detail="Telegram API endpoint is not allowed. Host must be one of: "
            + ", ".join(app_settings.telegram_allowed_hosts()),
        )
    return ep


def _build_settings_response(settings: BotSettings, status_info: Dict[str, Any]) -> BotSettingsResponse:
    """Serialize BotSettings for the dashboard — secrets masked, never raw."""
    return BotSettingsResponse(
        is_enabled=bool(settings.is_enabled),
        bot_token="",
        bot_token_masked=_mask_secret(settings.bot_token),
        api_id=settings.api_id,
        api_hash="",
        api_hash_masked=_mask_secret(settings.api_hash),
        allowed_datasets=settings.allowed_datasets or [],
        dataset_fields=settings.dataset_fields or {},
        dataset_display_fields=settings.dataset_display_fields or {},
        dataset_field_aliases=settings.dataset_field_aliases or {},
        initial_user_coins=settings.initial_user_coins if settings.initial_user_coins is not None else 100,
        referral_reward_coins=settings.referral_reward_coins if settings.referral_reward_coins is not None else 10,
        default_field_cost=settings.default_field_cost if settings.default_field_cost is not None else 5,
        dataset_field_costs=settings.dataset_field_costs or {},
        search_cache_max_records=getattr(settings, "search_cache_max_records", 15) or 15,
        search_cache_ttl_minutes=getattr(settings, "search_cache_ttl_minutes", 10) or 10,
        forced_join_enabled=bool(settings.forced_join_enabled),
        forced_join_bot_token="",
        forced_join_bot_token_masked=_mask_secret(settings.forced_join_bot_token),
        forced_join_api_endpoint=settings.forced_join_api_endpoint or "https://api.telegram.org",
        forced_join_channels=settings.forced_join_channels or [],
        result_bot_enabled=bool(settings.result_bot_enabled),
        result_bot_token="",
        result_bot_token_masked=_mask_secret(settings.result_bot_token),
        result_bot_username=settings.result_bot_username or "",
        result_bot_api_endpoint=settings.result_bot_api_endpoint or "https://api.telegram.org",
        is_running=status_info.get("is_running", False),
        bot_info=status_info.get("bot_info"),
        last_error=status_info.get("last_error"),
    )


@router.get("/settings", response_model=BotSettingsResponse)
async def get_bot_settings(
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """Retrieve current bot configuration and live running status."""
    res = await db.execute(select(BotSettings).where(BotSettings.id == 1))
    settings = res.scalar_one_or_none()

    if not settings:
        settings = BotSettings(
            id=1,
            is_enabled=False,
            bot_token="",
            allowed_datasets=[],
            dataset_fields={},
            dataset_display_fields={},
            dataset_field_aliases={},
            initial_user_coins=100,
            referral_reward_coins=10,
            default_field_cost=5,
            dataset_field_costs={},
            forced_join_enabled=False,
            forced_join_bot_token="",
            forced_join_api_endpoint="https://api.telegram.org",
            forced_join_channels=[],
            result_bot_enabled=False,
            result_bot_token="",
            result_bot_username="",
            result_bot_api_endpoint="https://api.telegram.org",
        )
        db.add(settings)
        await db.commit()
        await db.refresh(settings)

    manager = BotManager.get_instance()
    status_info = manager.get_status()

    if not status_info.get("bot_info") and settings.bot_token:
        try:
            from app.services.forced_join_service import get_bot_api_me
            ok_me, info_me, _ = await get_bot_api_me(settings.bot_token)
            if ok_me and info_me:
                status_info["bot_info"] = info_me
        except Exception:
            pass

    return _build_settings_response(settings, status_info)


@router.put("/settings", response_model=BotSettingsResponse)
async def update_bot_settings(
    req: UpdateBotSettingsRequest,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """Update bot configuration, save to database, and reload bot process."""
    res = await db.execute(select(BotSettings).where(BotSettings.id == 1))
    settings = res.scalar_one_or_none()

    if not settings:
        settings = BotSettings(id=1)
        db.add(settings)

    settings.is_enabled = req.is_enabled
    # Secrets are write-only: an empty/absent value keeps the stored secret,
    # only a non-empty string replaces it (the dashboard never echoes secrets).
    if req.bot_token is not None and req.bot_token.strip():
        settings.bot_token = req.bot_token.strip()
    if req.api_id is not None:
        settings.api_id = req.api_id
    if req.api_hash is not None and req.api_hash.strip():
        settings.api_hash = req.api_hash.strip()
    if req.allowed_datasets is not None:
        settings.allowed_datasets = req.allowed_datasets
    if req.dataset_fields is not None:
        settings.dataset_fields = req.dataset_fields
    if req.dataset_display_fields is not None:
        settings.dataset_display_fields = req.dataset_display_fields
    if req.dataset_field_aliases is not None:
        settings.dataset_field_aliases = req.dataset_field_aliases

    # Economy settings
    if req.initial_user_coins is not None:
        settings.initial_user_coins = max(0, req.initial_user_coins)
    if req.referral_reward_coins is not None:
        settings.referral_reward_coins = max(0, req.referral_reward_coins)
    if req.default_field_cost is not None:
        settings.default_field_cost = max(0, req.default_field_cost)
    if req.dataset_field_costs is not None:
        settings.dataset_field_costs = req.dataset_field_costs
    if req.search_cache_max_records is not None:
        settings.search_cache_max_records = max(1, min(200, req.search_cache_max_records))
    if req.search_cache_ttl_minutes is not None:
        settings.search_cache_ttl_minutes = max(1, min(1440, req.search_cache_ttl_minutes))

    # Forced join settings
    if req.forced_join_enabled is not None:
        settings.forced_join_enabled = req.forced_join_enabled
    if req.forced_join_bot_token is not None and req.forced_join_bot_token.strip():
        settings.forced_join_bot_token = req.forced_join_bot_token.strip()
    if req.forced_join_api_endpoint is not None:
        settings.forced_join_api_endpoint = _validate_telegram_endpoint(req.forced_join_api_endpoint)
    if req.forced_join_channels is not None:
        settings.forced_join_channels = req.forced_join_channels

    # Protected Result Display Bot settings
    if req.result_bot_enabled is not None:
        settings.result_bot_enabled = req.result_bot_enabled
    if req.result_bot_token is not None and req.result_bot_token.strip():
        settings.result_bot_token = req.result_bot_token.strip()
    if req.result_bot_api_endpoint is not None:
        settings.result_bot_api_endpoint = _validate_telegram_endpoint(req.result_bot_api_endpoint)

    # Automatically sync result_bot_username from Telegram API
    if settings.result_bot_token:
        try:
            from app.services.forced_join_service import get_bot_api_me
            ep = settings.result_bot_api_endpoint or "https://api.telegram.org"
            ok_me, info_me, _ = await get_bot_api_me(settings.result_bot_token, ep)
            if ok_me and info_me and info_me.get("username"):
                settings.result_bot_username = info_me["username"]
        except Exception as e:
            logger.warning(f"Could not sync result_bot_username: {e}")

    settings.updated_at = datetime.datetime.utcnow()
    await db.commit()
    await db.refresh(settings)

    # Apply to bot runtime
    manager = BotManager.get_instance()
    if settings.is_enabled:
        await manager.restart()
    else:
        await manager.stop()

    # Apply to result bot runtime
    rmanager = ResultBotManager.get_instance()
    if settings.result_bot_enabled and (settings.result_bot_token or "").strip():
        await rmanager.restart()
    else:
        await rmanager.stop()

    status_info = manager.get_status()

    await record_admin_action(
        db,
        user_id=current_user.id,
        username=current_user.username,
        action="bot.settings.update",
        target_type="bot_settings",
        target_id=1,
        detail={
            "is_enabled": settings.is_enabled,
            "forced_join_enabled": settings.forced_join_enabled,
            "result_bot_enabled": settings.result_bot_enabled,
            "allowed_datasets_count": len(settings.allowed_datasets or []),
        },
    )

    return _build_settings_response(settings, status_info)


async def _resolve_test_token(req: TestBotConnectionRequest, field: str) -> str:
    """Use the request token, or fall back to the stored secret when use_stored."""
    if (req.bot_token or "").strip():
        return req.bot_token.strip()
    if req.use_stored:
        res = await db_session_local().execute(
            __import__("sqlalchemy").select(BotSettings).where(BotSettings.id == 1)
        )
        st = res.scalar_one_or_none()
        stored = (getattr(st, field, "") or "").strip() if st else ""
        if stored:
            return stored
    raise HTTPException(status_code=400, detail="Bot token is required (none stored).")


def db_session_local():
    from app.db.session import AsyncSessionLocal

    return AsyncSessionLocal()


@router.post("/test", response_model=TestBotConnectionResponse)
async def test_bot_connection(
    req: TestBotConnectionRequest,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """Test Telegram bot token validity via direct Telegram Bot API getMe call."""
    token = await _resolve_test_token(req, "bot_token")
    ok, bot_info, err = await get_bot_api_me(token)
    return TestBotConnectionResponse(
        success=ok,
        bot_info=bot_info,
        error=err,
    )


@router.post("/forced-join/test", response_model=TestBotConnectionResponse)
async def test_forced_join_token(
    req: TestBotConnectionRequest,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """Test dedicated forced join bot token validity via Telegram Bot API."""
    token = await _resolve_test_token(req, "forced_join_bot_token")
    ok, bot_info, err = await get_bot_api_me(token)
    return TestBotConnectionResponse(
        success=ok,
        bot_info=bot_info,
        error=err,
    )


@router.post("/result-bot/test", response_model=TestBotConnectionResponse)
async def test_result_bot_token(
    req: TestBotConnectionRequest,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """
    Test protected result display bot token.
    On success, caches the bot username in settings for deep-link buttons.
    """
    from app.services.result_bot_service import get_result_bot_me

    endpoint = "https://api.telegram.org"
    res = await db.execute(select(BotSettings).where(BotSettings.id == 1))
    st = res.scalar_one_or_none()
    if st and st.result_bot_api_endpoint:
        endpoint = st.result_bot_api_endpoint

    token = (req.bot_token or "").strip()
    if not token and req.use_stored and st:
        token = (st.result_bot_token or "").strip()
    if not token:
        raise HTTPException(status_code=400, detail="Bot token is required (none stored).")

    ok, bot_info, err = await get_result_bot_me(token, endpoint)
    if ok and bot_info and st and token:
        st.result_bot_token = token
        st.result_bot_username = bot_info.get("username") or ""
        st.updated_at = datetime.datetime.utcnow()
        await db.commit()

        # Restart result bot instance with the verified token
        rmanager = ResultBotManager.get_instance()
        await rmanager.restart()
    return TestBotConnectionResponse(
        success=ok,
        bot_info=bot_info,
        error=err,
    )


@router.post("/channels/add", response_model=AddForcedJoinChannelResponse)
async def add_forced_join_channel(
    req: AddForcedJoinChannelRequest,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """
    Validate and add a forced join channel via official Telegram Bot API:
    - Verifies channel exists and fetches title/link
    - Verifies that the forced-join bot is an administrator in that channel
    """
    res = await db.execute(select(BotSettings).where(BotSettings.id == 1))
    settings = res.scalar_one_or_none()
    if not settings:
        raise HTTPException(status_code=400, detail="BotSettings record not found.")

    token = settings.forced_join_bot_token or settings.bot_token
    if not token:
        raise HTTPException(
            status_code=400,
            detail="Please configure and save the Forced Join Bot Token before adding channels.",
        )

    endpoint = _validate_telegram_endpoint(settings.forced_join_api_endpoint or "https://api.telegram.org")
    ok, ch_info, err = await verify_and_fetch_channel_info(req.channel, token, endpoint)
    if not ok or not ch_info:
        return AddForcedJoinChannelResponse(success=False, error=err or "Channel verification failed.")

    # Check if already added
    channels = list(settings.forced_join_channels or [])
    if any(str(c.get("chat_id")) == str(ch_info["chat_id"]) for c in channels):
        return AddForcedJoinChannelResponse(
            success=False,
            error=f"Channel '{ch_info['title']}' is already in the forced join list.",
        )

    channels.append(ch_info)
    settings.forced_join_channels = channels
    settings.updated_at = datetime.datetime.utcnow()
    await db.commit()

    await record_admin_action(
        db,
        user_id=current_user.id,
        username=current_user.username,
        action="bot.fjoin_channel.add",
        target_type="channel",
        target_id=ch_info.get("chat_id"),
        detail={"title": ch_info.get("title")},
    )

    return AddForcedJoinChannelResponse(success=True, channel=ch_info)


@router.delete("/channels/{chat_id}")
async def remove_forced_join_channel(
    chat_id: str,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """Remove a channel from the forced join list."""
    res = await db.execute(select(BotSettings).where(BotSettings.id == 1))
    settings = res.scalar_one_or_none()
    if not settings:
        raise HTTPException(status_code=400, detail="BotSettings not found.")

    channels = list(settings.forced_join_channels or [])
    clean_channels = [c for c in channels if str(c.get("chat_id")) != str(chat_id)]
    settings.forced_join_channels = clean_channels
    settings.updated_at = datetime.datetime.utcnow()
    await db.commit()
    await record_admin_action(
        db,
        user_id=current_user.id,
        username=current_user.username,
        action="bot.fjoin_channel.remove",
        target_type="channel",
        target_id=chat_id,
    )
    return {"success": True, "remaining_count": len(clean_channels)}


@router.get("/forced-join/stats")
async def get_forced_join_statistics(
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """Retrieve aggregate statistics for forced-join channels and member verifications."""
    stats = await get_forced_join_stats(db)
    return stats


@router.get("/forced-join/logs")
async def get_forced_join_verification_logs(
    response: Response,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """Retrieve recent user verification logs for forced join."""
    logs, total = await list_forced_join_logs(db, limit=limit, offset=offset)
    response.headers["X-Total-Count"] = str(total)
    return logs


@router.post("/restart")
async def restart_bot_instance(
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """Force restart the bot instance."""
    manager = BotManager.get_instance()
    success = await manager.restart()
    status_info = manager.get_status()
    await record_admin_action(
        db=None,
        username=current_user.username,
        user_id=current_user.id,
        action="bot.restart",
        target_type="bot",
        target_id="main",
        status_code=200 if success else 500,
    )
    return {
        "success": success,
        "is_running": status_info.get("is_running", False),
        "bot_info": status_info.get("bot_info"),
        "error": status_info.get("last_error"),
    }


@router.post("/result-bot/restart")
async def restart_result_bot_instance(
    current_user: User = Depends(get_current_superuser),
):
    """Force restart the dedicated Kurigram result display bot instance."""
    rmanager = ResultBotManager.get_instance()
    success = await rmanager.restart()
    status_info = rmanager.get_status()
    await record_admin_action(
        db=None,
        username=current_user.username,
        user_id=current_user.id,
        action="bot.result_restart",
        target_type="bot",
        target_id="result",
        status_code=200 if success else 500,
    )
    return {
        "success": success,
        "is_running": status_info.get("is_running", False),
        "bot_info": status_info.get("bot_info"),
        "error": status_info.get("last_error"),
    }


# ================= BOT USERS MANAGEMENT =================

@router.get("/users")
async def list_bot_users(
    response: Response,
    search: Optional[str] = Query(None),
    is_banned: Optional[bool] = Query(None),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """List bot users with optional search and ban-status filter, returns X-Total-Count."""
    q = select(BotUser)
    count_q = select(func.count(BotUser.user_id))

    if search:
        s = f"%{escape_like(search.strip())}%"
        user_id_int = int(search.strip()) if search.strip().isdigit() else None
        if user_id_int:
            q = q.where(or_(BotUser.user_id == user_id_int, BotUser.username.ilike(s), BotUser.first_name.ilike(s)))
            count_q = count_q.where(or_(BotUser.user_id == user_id_int, BotUser.username.ilike(s), BotUser.first_name.ilike(s)))
        else:
            q = q.where(or_(BotUser.username.ilike(s), BotUser.first_name.ilike(s)))
            count_q = count_q.where(or_(BotUser.username.ilike(s), BotUser.first_name.ilike(s)))

    if is_banned is not None:
        q = q.where(BotUser.is_banned == is_banned)
        count_q = count_q.where(BotUser.is_banned == is_banned)

    total_count = (await db.execute(count_q)).scalar() or 0
    response.headers["X-Total-Count"] = str(total_count)

    q = q.order_by(desc(BotUser.last_active_at)).offset(offset).limit(limit)
    res = await db.execute(q)
    users = res.scalars().all()

    return [
        BotUserResponse(
            user_id=u.user_id,
            first_name=u.first_name or "",
            username=u.username,
            coins=u.coins or 0,
            total_spent_coins=u.total_spent_coins or 0,
            invited_by=u.invited_by,
            referral_count=u.referral_count or 0,
            lang=u.lang or "fa",
            has_started=bool(u.has_started),
            is_banned=bool(u.is_banned),
            banned_until=u.banned_until.isoformat() if u.banned_until else None,
            is_exempt_from_forced_join=bool(u.is_exempt_from_forced_join),
            allowed_datasets=u.allowed_datasets,
            created_at=u.created_at.isoformat() if u.created_at else None,
            last_active_at=u.last_active_at.isoformat() if u.last_active_at else None,
        )
        for u in users
    ]


@router.get("/users/{user_id}", response_model=BotUserResponse)
async def get_bot_user_detail(
    user_id: int,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """Fetch detail for a specific bot user."""
    res = await db.execute(select(BotUser).where(BotUser.user_id == user_id))
    u = res.scalar_one_or_none()
    if not u:
        raise HTTPException(status_code=404, detail="Bot user not found.")

    return BotUserResponse(
        user_id=u.user_id,
        first_name=u.first_name or "",
        username=u.username,
        coins=u.coins or 0,
        total_spent_coins=u.total_spent_coins or 0,
        invited_by=u.invited_by,
        referral_count=u.referral_count or 0,
        lang=u.lang or "fa",
        has_started=bool(u.has_started),
        is_banned=bool(u.is_banned),
        banned_until=u.banned_until.isoformat() if u.banned_until else None,
        is_exempt_from_forced_join=bool(u.is_exempt_from_forced_join),
        allowed_datasets=u.allowed_datasets,
        created_at=u.created_at.isoformat() if u.created_at else None,
        last_active_at=u.last_active_at.isoformat() if u.last_active_at else None,
    )


@router.put("/users/{user_id}", response_model=BotUserResponse)
async def update_bot_user(
    user_id: int,
    req: UpdateBotUserRequest,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """Update coins, ban/timed-ban status, forced-join exemption, or allowed datasets of a bot user."""
    res = await db.execute(select(BotUser).where(BotUser.user_id == user_id))
    u = res.scalar_one_or_none()
    if not u:
        raise HTTPException(status_code=404, detail="Bot user not found.")

    old_coins = u.coins or 0
    if req.coins is not None:
        u.coins = max(0, req.coins)
        log_bot_activity(user_id, "admin_adjustment", {"mode": "set", "amount": req.coins, "balance_after": u.coins})
    elif req.coin_adjustment is not None:
        u.coins = max(0, old_coins + req.coin_adjustment)
        log_bot_activity(user_id, "admin_adjustment", {"mode": "adjust", "delta": req.coin_adjustment, "balance_after": u.coins})

    if req.is_banned is not None:
        u.is_banned = bool(req.is_banned)
        if not req.is_banned:
            u.banned_until = None
        _store_set(f"bot:user_banned:{user_id}", "1" if req.is_banned else "0", ex=180)
        log_bot_activity(user_id, "admin_ban" if req.is_banned else "admin_unban", {"is_permanent": True})

    if "banned_until" in req.model_fields_set:
        if req.banned_until:
            try:
                b_dt = datetime.datetime.fromisoformat(req.banned_until.replace("Z", "+00:00")).replace(tzinfo=None)
                u.banned_until = b_dt
                u.is_banned = False
                _store_set(f"bot:user_banned:{user_id}", "1", ex=180)
                log_bot_activity(user_id, "admin_timed_ban", {"banned_until": b_dt.isoformat()})
            except Exception:
                raise HTTPException(status_code=400, detail="Invalid banned_until datetime format.")
        else:
            u.banned_until = None
            _store_set(f"bot:user_banned:{user_id}", "1" if u.is_banned else "0", ex=180)

    if req.is_exempt_from_forced_join is not None:
        u.is_exempt_from_forced_join = bool(req.is_exempt_from_forced_join)
        _store_set(f"bot:fjoin_exempt:{user_id}", "1" if req.is_exempt_from_forced_join else "0", ex=600)
        log_bot_activity(user_id, "admin_fjoin_exemption", {"is_exempt": bool(req.is_exempt_from_forced_join)})

    if "allowed_datasets" in req.model_fields_set:
        # None or empty list = no restriction (all datasets)
        u.allowed_datasets = req.allowed_datasets if req.allowed_datasets and len(req.allowed_datasets) > 0 else None
        log_bot_activity(user_id, "admin_allowed_datasets", {"allowed_datasets": u.allowed_datasets})

    u.last_active_at = datetime.datetime.utcnow()
    await db.commit()
    await db.refresh(u)

    await record_admin_action(
        db,
        user_id=current_user.id,
        username=current_user.username,
        action="bot.user.update",
        target_type="bot_user",
        target_id=user_id,
        detail={"fields": sorted(req.model_fields_set)},
    )

    return BotUserResponse(
        user_id=u.user_id,
        first_name=u.first_name or "",
        username=u.username,
        coins=u.coins or 0,
        total_spent_coins=u.total_spent_coins or 0,
        invited_by=u.invited_by,
        referral_count=u.referral_count or 0,
        lang=u.lang or "fa",
        has_started=bool(u.has_started),
        is_banned=bool(u.is_banned),
        banned_until=u.banned_until.isoformat() if u.banned_until else None,
        is_exempt_from_forced_join=bool(u.is_exempt_from_forced_join),
        allowed_datasets=u.allowed_datasets,
        created_at=u.created_at.isoformat() if u.created_at else None,
        last_active_at=u.last_active_at.isoformat() if u.last_active_at else None,
    )


@router.post("/users/bulk")
async def bulk_bot_user_action(
    req: BulkBotUserActionRequest,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """Perform bulk operations across multiple users."""
    if not req.user_ids:
        return {"success": True, "affected": 0}

    action = req.action.lower().strip()
    amount = req.amount or 0
    allowed_actions = {
        "ban", "unban", "timed_ban", "exempt_fjoin", "unexempt_fjoin",
        "add_coins", "deduct_coins", "set_coins",
    }
    if action not in allowed_actions:
        raise HTTPException(status_code=400, detail=f"Unknown bulk action '{action}'.")

    res = await db.execute(select(BotUser).where(BotUser.user_id.in_(req.user_ids)))
    users = res.scalars().all()
    affected = len(users)

    now = datetime.datetime.utcnow()
    for u in users:
        u.last_active_at = now
        if action == "ban":
            u.is_banned = True
            u.banned_until = None
            _store_set(f"bot:user_banned:{u.user_id}", "1", ex=180)
            log_bot_activity(u.user_id, "admin_ban", {"is_permanent": True})
        elif action == "unban":
            u.is_banned = False
            u.banned_until = None
            _store_set(f"bot:user_banned:{u.user_id}", "0", ex=180)
            log_bot_activity(u.user_id, "admin_unban", {})
        elif action == "timed_ban" and req.banned_until:
            try:
                b_dt = datetime.datetime.fromisoformat(req.banned_until.replace("Z", "+00:00")).replace(tzinfo=None)
                u.banned_until = b_dt
                u.is_banned = False
                _store_set(f"bot:user_banned:{u.user_id}", "1", ex=180)
                log_bot_activity(u.user_id, "admin_timed_ban", {"banned_until": b_dt.isoformat()})
            except Exception:
                pass
        elif action == "exempt_fjoin":
            u.is_exempt_from_forced_join = True
            _store_set(f"bot:fjoin_exempt:{u.user_id}", "1", ex=600)
            log_bot_activity(u.user_id, "admin_fjoin_exemption", {"is_exempt": True})
        elif action == "unexempt_fjoin":
            u.is_exempt_from_forced_join = False
            _store_set(f"bot:fjoin_exempt:{u.user_id}", "0", ex=600)
            log_bot_activity(u.user_id, "admin_fjoin_exemption", {"is_exempt": False})
        elif action == "add_coins":
            u.coins = (u.coins or 0) + max(0, amount)
            log_bot_activity(u.user_id, "admin_adjustment", {"mode": "add", "amount": amount, "balance_after": u.coins})
        elif action == "deduct_coins":
            u.coins = max(0, (u.coins or 0) - max(0, amount))
            log_bot_activity(u.user_id, "admin_adjustment", {"mode": "deduct", "amount": amount, "balance_after": u.coins})
        elif action == "set_coins":
            u.coins = max(0, amount)
            log_bot_activity(u.user_id, "admin_adjustment", {"mode": "set", "amount": amount, "balance_after": u.coins})

    await db.commit()
    await record_admin_action(
        db,
        user_id=current_user.id,
        username=current_user.username,
        action=f"bot.user.bulk_{action}",
        target_type="bot_user",
        target_id=None,
        detail={"affected": affected, "amount": amount},
    )
    return {"success": True, "action": action, "affected": affected}


# ================= AUDIT & ACTIVITY LOGS =================

@router.get("/logs")
async def get_bot_activity_logs(
    response: Response,
    user_id: Optional[int] = Query(None),
    activity_type: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """Retrieve paginated activity and transaction audit logs for bot users."""
    logs, total = await list_bot_activities(
        db,
        user_id=user_id,
        activity_type=activity_type,
        limit=limit,
        offset=offset,
    )
    response.headers["X-Total-Count"] = str(total)

    return [
        BotActivityLogResponse(
            id=log.id,
            user_id=log.user_id,
            activity_type=log.activity_type,
            details=log.details or {},
            created_at=log.created_at.isoformat() if log.created_at else None,
        )
        for log in logs
    ]


@router.get("/users/{user_id}/logs")
async def get_single_user_activity_logs(
    user_id: int,
    response: Response,
    activity_type: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """Retrieve activity and search transaction logs for a single user."""
    logs, total = await list_bot_activities(
        db,
        user_id=user_id,
        activity_type=activity_type,
        limit=limit,
        offset=offset,
    )
    response.headers["X-Total-Count"] = str(total)

    return [
        BotActivityLogResponse(
            id=log.id,
            user_id=log.user_id,
            activity_type=log.activity_type,
            details=log.details or {},
            created_at=log.created_at.isoformat() if log.created_at else None,
        )
        for log in logs
    ]


# ================= GIFT CODES MANAGEMENT =================

@router.get("/gift-codes")
async def get_gift_codes_list(
    response: Response,
    search: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """List gift codes with search and pagination, returns X-Total-Count."""
    codes, total = await list_gift_codes(db, search=search, limit=limit, offset=offset)
    response.headers["X-Total-Count"] = str(total)

    return [
        GiftCodeResponse(
            id=c.id,
            code=c.code,
            coins=c.coins,
            max_uses=c.max_uses,
            used_count=c.used_count,
            expires_at=c.expires_at.isoformat() if c.expires_at else None,
            allowed_user_ids=c.allowed_user_ids,
            note=c.note,
            is_active=bool(c.is_active),
            created_at=c.created_at.isoformat() if c.created_at else None,
        )
        for c in codes
    ]


@router.post("/gift-codes", response_model=GiftCodeResponse)
async def create_gift_code(
    req: GiftCodeCreateRequest,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """Create a new gift code."""
    raw_code = (req.code or "").strip().upper()
    if not raw_code:
        raw_code = generate_random_code(prefix="XRC", length=8)

    # Check collision
    existing = await db.execute(select(GiftCode).where(GiftCode.code == raw_code))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail=f"Gift code '{raw_code}' already exists.")

    expires_dt = None
    if req.expires_at:
        try:
            expires_dt = datetime.datetime.fromisoformat(req.expires_at.replace("Z", "+00:00")).replace(tzinfo=None)
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid expires_at format. Use ISO format.")

    gift_code = GiftCode(
        code=raw_code,
        coins=max(1, req.coins),
        max_uses=req.max_uses if req.max_uses and req.max_uses > 0 else None,
        expires_at=expires_dt,
        allowed_user_ids=req.allowed_user_ids,
        note=req.note,
        is_active=req.is_active,
        created_at=datetime.datetime.utcnow(),
    )
    db.add(gift_code)
    await db.commit()
    await db.refresh(gift_code)

    await record_admin_action(
        db,
        user_id=current_user.id,
        username=current_user.username,
        action="bot.gift_code.create",
        target_type="gift_code",
        target_id=gift_code.code,
        detail={"coins": gift_code.coins, "max_uses": gift_code.max_uses},
    )

    return GiftCodeResponse(
        id=gift_code.id,
        code=gift_code.code,
        coins=gift_code.coins,
        max_uses=gift_code.max_uses,
        used_count=gift_code.used_count,
        expires_at=gift_code.expires_at.isoformat() if gift_code.expires_at else None,
        allowed_user_ids=gift_code.allowed_user_ids,
        note=gift_code.note,
        is_active=bool(gift_code.is_active),
        created_at=gift_code.created_at.isoformat() if gift_code.created_at else None,
    )


@router.put("/gift-codes/{code_id}", response_model=GiftCodeResponse)
async def update_gift_code(
    code_id: int,
    req: GiftCodeUpdateRequest,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """Update gift code properties."""
    res = await db.execute(select(GiftCode).where(GiftCode.id == code_id))
    c = res.scalar_one_or_none()
    if not c:
        raise HTTPException(status_code=404, detail="Gift code not found.")

    if req.coins is not None:
        c.coins = max(1, req.coins)
    if "max_uses" in req.model_fields_set:
        c.max_uses = req.max_uses if req.max_uses and req.max_uses > 0 else None
    if "expires_at" in req.model_fields_set:
        if req.expires_at:
            try:
                c.expires_at = datetime.datetime.fromisoformat(req.expires_at.replace("Z", "+00:00")).replace(tzinfo=None)
            except Exception:
                raise HTTPException(status_code=400, detail="Invalid expires_at format.")
        else:
            c.expires_at = None
    if "allowed_user_ids" in req.model_fields_set:
        c.allowed_user_ids = req.allowed_user_ids
    if req.note is not None:
        c.note = req.note
    if req.is_active is not None:
        c.is_active = bool(req.is_active)

    await db.commit()
    await db.refresh(c)

    await record_admin_action(
        db,
        user_id=current_user.id,
        username=current_user.username,
        action="bot.gift_code.update",
        target_type="gift_code",
        target_id=c.code,
        detail={"fields": sorted(req.model_fields_set)},
    )

    return GiftCodeResponse(
        id=c.id,
        code=c.code,
        coins=c.coins,
        max_uses=c.max_uses,
        used_count=c.used_count,
        expires_at=c.expires_at.isoformat() if c.expires_at else None,
        allowed_user_ids=c.allowed_user_ids,
        note=c.note,
        is_active=bool(c.is_active),
        created_at=c.created_at.isoformat() if c.created_at else None,
    )


@router.delete("/gift-codes/{code_id}")
async def delete_gift_code(
    code_id: int,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """Delete a gift code and its redemption history."""
    res = await db.execute(select(GiftCode).where(GiftCode.id == code_id))
    c = res.scalar_one_or_none()
    if not c:
        raise HTTPException(status_code=404, detail="Gift code not found.")

    await record_admin_action(
        db,
        user_id=current_user.id,
        username=current_user.username,
        action="bot.gift_code.delete",
        target_type="gift_code",
        target_id=c.code,
    )
    await db.delete(c)
    await db.commit()
    return {"success": True, "deleted_id": code_id}


@router.get("/gift-codes/{code_id}/redemptions")
async def list_gift_code_redemptions(
    code_id: int,
    response: Response,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """List redemptions of a specific gift code with total count."""
    redemptions, total = await get_gift_code_redemptions(db, code_id=code_id, limit=limit, offset=offset)
    response.headers["X-Total-Count"] = str(total)
    return redemptions


# ================= ADMIN BOT CONTROLS (broadcast / DM / runtime stats) =================

@router.post("/broadcast", response_model=BotBroadcastResponse)
async def broadcast_to_bot_users(
    req: BotBroadcastRequest,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """
    Send an announcement to bot users from the dashboard.
    Rate limited server-side (~14 msg/s) with FloodWait handling.
    """
    manager = BotManager.get_instance()
    try:
        result = await manager.send_admin_broadcast(req.message.strip(), only_active=req.only_active)
    except RuntimeError as e:
        return BotBroadcastResponse(success=False, error=str(e))

    await record_admin_action(
        db,
        user_id=current_user.id,
        username=current_user.username,
        action="bot.broadcast",
        target_type="bot",
        target_id="main",
        detail={"queued": result["queued"], "sent": result["sent"], "failed": result["failed"]},
    )
    return BotBroadcastResponse(success=True, **result)


@router.post("/users/{user_id}/message", response_model=BotBroadcastResponse)
async def direct_message_bot_user(
    user_id: int,
    req: BotDirectMessageRequest,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """Send a direct message to a single bot user from the dashboard."""
    res = await db.execute(select(BotUser).where(BotUser.user_id == user_id))
    u = res.scalar_one_or_none()
    if not u:
        raise HTTPException(status_code=404, detail="Bot user not found.")

    manager = BotManager.get_instance()
    try:
        ok, err = await manager.send_admin_dm(user_id, req.message.strip())
    except RuntimeError as e:
        return BotBroadcastResponse(success=False, error=str(e))

    await record_admin_action(
        db,
        user_id=current_user.id,
        username=current_user.username,
        action="bot.dm",
        target_type="bot_user",
        target_id=user_id,
        status_code=200 if ok else 500,
    )
    return BotBroadcastResponse(success=ok, queued=1, sent=1 if ok else 0, failed=0 if ok else 1, error=err)


@router.get("/runtime-stats", response_model=BotRuntimeStatsResponse)
async def get_bot_runtime_stats(
    current_user: User = Depends(get_current_superuser),
):
    """Live rolling-24h bot telemetry for the admin dashboard health panel."""
    manager = BotManager.get_instance()
    rmanager = ResultBotManager.get_instance()
    return BotRuntimeStatsResponse(
        is_running=bool(manager.is_running),
        result_bot_running=bool(rmanager.is_running),
        events=get_bot_event_counts(),
    )

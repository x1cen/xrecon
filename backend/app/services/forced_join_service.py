"""
Forced Join verification service using official Telegram Bot API (HTTP / httpx).
Supports custom bot token, custom HTTP API endpoint, bot-generated invite links,
channel/group validation, 15-minute Redis caching, and verification audit logs.
"""
import asyncio
import datetime
import logging
from typing import Dict, Any, Optional, Tuple, List
import httpx
from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.redis_service import get_redis_client
from app.db.session import AsyncSessionLocal
from app.db.models import ForcedJoinVerificationLog, BotSettings, BotUser
from app.services.bot_log_service import log_bot_activity

logger = logging.getLogger("xrecon.forced_join")


def _get_redis_fjoin_cache(user_id: int, chat_id: str | int) -> bool:
    """Check 15-minute Redis cache for channel membership."""
    client = get_redis_client()
    if client:
        try:
            val = client.get(f"bot:fjoin:{user_id}:{chat_id}")
            if val is not None:
                return True
        except Exception:
            pass
    return False


def _set_redis_fjoin_cache(user_id: int, chat_id: str | int, ttl_sec: int = 900) -> None:
    """Cache successful channel membership in Redis for 15 minutes."""
    client = get_redis_client()
    if client:
        try:
            client.setex(f"bot:fjoin:{user_id}:{chat_id}", ttl_sec, "1")
        except Exception:
            pass


async def get_bot_api_me(bot_token: str, endpoint: str = "https://api.telegram.org") -> Tuple[bool, Optional[Dict[str, Any]], Optional[str]]:
    """Verify bot token and get bot identity via Telegram Bot API."""
    token = bot_token.strip()
    if not token:
        return False, None, "Bot token cannot be empty."

    base = endpoint.rstrip("/") if endpoint else "https://api.telegram.org"
    url = f"{base}/bot{token}/getMe"
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(url)
            data = resp.json()
            if data.get("ok"):
                return True, data.get("result"), None
            return False, None, data.get("description", "Failed to connect to Telegram Bot API.")
    except Exception as e:
        return False, None, str(e)


async def verify_and_fetch_channel_info(
    channel_input: str,
    bot_token: str,
    endpoint: str = "https://api.telegram.org",
) -> Tuple[bool, Optional[Dict[str, Any]], Optional[str]]:
    """
    Validate a channel/group via official Telegram Bot API:
    1. Fetches channel title, chat_id, and type.
    2. Verifies that the bot is an administrator with can_invite_users permission.
    3. The bot explicitly creates its own dedicated, trackable invite link using createChatInviteLink.
    """
    token = bot_token.strip()
    if not token:
        return False, None, "Forced join bot token is not configured. Please set the token first."

    clean_input = channel_input.strip()
    if clean_input.startswith("https://t.me/"):
        clean_input = clean_input.replace("https://t.me/", "")
    if clean_input.startswith("t.me/"):
        clean_input = clean_input.replace("t.me/", "")

    if not clean_input.startswith("@") and not clean_input.startswith("-") and not clean_input.isdigit():
        clean_input = f"@{clean_input}"

    # 1. Get Bot's own user ID
    ok, bot_me, err = await get_bot_api_me(token, endpoint)
    if not ok or not bot_me:
        return False, None, f"Bot token verification failed: {err}"
    bot_id = bot_me["id"]

    base = endpoint.rstrip("/") if endpoint else "https://api.telegram.org"

    # 2. Get Chat info
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            get_chat_url = f"{base}/bot{token}/getChat"
            chat_resp = await client.get(get_chat_url, params={"chat_id": clean_input})
            chat_data = chat_resp.json()

            if not chat_data.get("ok"):
                return False, None, f"Channel not found: {chat_data.get('description', 'Unknown error')}"

            chat = chat_data["result"]
            chat_id = chat["id"]
            title = chat.get("title") or clean_input
            username = chat.get("username")
            chat_type = chat.get("type", "channel")

            # 3. Check Bot's membership & admin permissions in the channel
            get_member_url = f"{base}/bot{token}/getChatMember"
            member_resp = await client.get(get_member_url, params={"chat_id": chat_id, "user_id": bot_id})
            member_data = member_resp.json()

            if not member_data.get("ok"):
                return False, None, f"Could not verify bot permissions in channel: {member_data.get('description')}"

            member_info = member_data["result"]
            status = member_info.get("status")
            if status not in ("creator", "administrator"):
                return False, None, "The bot is not an administrator in this channel. Please add the bot as admin first!"

            # 4. Explicitly create the bot's own invite link using createChatInviteLink
            create_link_url = f"{base}/bot{token}/createChatInviteLink"
            link_resp = await client.post(
                create_link_url,
                json={"chat_id": chat_id, "name": "XRecon Auth"}
            )
            link_data = link_resp.json()

            bot_invite_link = None
            if link_data.get("ok"):
                bot_invite_link = link_data["result"].get("invite_link")
            else:
                # If createChatInviteLink failed, verify if bot lacks can_invite_users
                desc = link_data.get("description", "Unknown error")
                return False, None, f"Bot is admin, but lacks permission to create invite links (can_invite_users required): {desc}"

            return True, {
                "chat_id": str(chat_id),
                "title": title,
                "username": username,
                "chat_type": chat_type,
                "invite_link": bot_invite_link or (f"https://t.me/{username}" if username else f"https://t.me/c/{abs(chat_id)}"),
                "joined_users_count": 0,
                "created_at": datetime.datetime.utcnow().isoformat(),
                "last_verified_at": None,
            }, None
    except Exception as e:
        logger.exception(f"Error validating channel: {e}")
        return False, None, f"Network error connecting to Telegram Bot API: {e}"


async def record_channel_verification(
    user_id: int,
    chat_id: str | int,
    channel_title: str,
    invite_link: Optional[str] = None,
) -> None:
    """
    Log user's channel join verification and increment channel joined_users_count.
    """
    try:
        async with AsyncSessionLocal() as db:
            # 1. Record log
            log = ForcedJoinVerificationLog(
                user_id=user_id,
                chat_id=str(chat_id),
                channel_title=channel_title,
                invite_link=invite_link,
                verified_at=datetime.datetime.utcnow(),
            )
            db.add(log)

            # 2. Update joined_users_count in BotSettings.forced_join_channels
            res = await db.execute(select(BotSettings).where(BotSettings.id == 1))
            st = res.scalar_one_or_none()
            if st and st.forced_join_channels:
                channels = list(st.forced_join_channels)
                changed = False
                for ch in channels:
                    if str(ch.get("chat_id")) == str(chat_id):
                        ch["joined_users_count"] = ch.get("joined_users_count", 0) + 1
                        ch["last_verified_at"] = datetime.datetime.utcnow().isoformat()
                        changed = True
                if changed:
                    st.forced_join_channels = channels
                    st.updated_at = datetime.datetime.utcnow()

            await db.commit()

        # Also log general bot activity
        log_bot_activity(
            user_id=user_id,
            activity_type="fjoin_verified",
            details={
                "chat_id": str(chat_id),
                "channel_title": channel_title,
            },
        )
    except Exception as e:
        logger.warning(f"Error recording channel verification for user {user_id}: {e}")


async def check_user_channel_membership(
    user_id: int,
    chat_id: str | int,
    bot_token: str,
    endpoint: str = "https://api.telegram.org",
    channel_title: Optional[str] = None,
    invite_link: Optional[str] = None,
) -> bool:
    """
    Check if a user is a member of the given channel.
    Uses 15-minute Redis cache to completely eliminate Telegram floodwait limits.

    Error handling:
    - "participant/user not found" -> the user genuinely is not a member (False).
    - Any other API error ("chat not found", "member list is inaccessible", ...)
      is a BOT/CHANNEL configuration problem, not the user's fault — fail open
      (True) so users aren't blamed for a broken setup, and log it loudly.
    """
    # 1. Check Redis cache first
    if _get_redis_fjoin_cache(user_id, chat_id):
        return True

    token = bot_token.strip()
    if not token:
        return True  # If token not configured, don't block user

    base = endpoint.rstrip("/") if endpoint else "https://api.telegram.org"
    url = f"{base}/bot{token}/getChatMember"

    async with httpx.AsyncClient(timeout=8.0) as client:
        resp = await client.get(url, params={"chat_id": chat_id, "user_id": user_id})
        data = resp.json()

        if data.get("ok"):
            result = data["result"]
            status = result.get("status")
            if status in ("creator", "administrator", "member"):
                # Cache in Redis for 15 minutes (900 seconds)
                _set_redis_fjoin_cache(user_id, chat_id, ttl_sec=900)
                # Record verification asynchronously
                try:
                    loop = asyncio.get_running_loop()
                    loop.create_task(record_channel_verification(user_id, chat_id, channel_title or str(chat_id), invite_link))
                except RuntimeError:
                    pass
                return True
            if status == "restricted":
                # A restricted user can still be a current member (is_member=True);
                # restricted with is_member=False means banned/kicked.
                if result.get("is_member") is True:
                    _set_redis_fjoin_cache(user_id, chat_id, ttl_sec=900)
                    return True
                return False
            return False  # left / kicked

        # --- API returned an error: classify it ---
        description = str(data.get("description", "")).lower()
        if "participant not found" in description or "user not found" in description:
            return False  # genuinely not a member of the chat

        # Configuration problem (stale chat_id, bot removed, bot not admin...).
        logger.warning(
            f"Forced-join config error for chat {chat_id}: {data.get('description')} "
            f"— failing open for user {user_id}. Re-add the bot as channel admin "
            f"or re-add the channel in the dashboard."
        )

        # Self-heal: the channel may have been deleted/recreated (same @username,
        # new chat_id). Re-resolve via username and persist the fresh chat_id.
        healed = await _try_heal_stale_channel_id(chat_id, token, base, user_id)
        return healed

    # Unreachable, kept for safety
    return True


async def _try_heal_stale_channel_id(
    stale_chat_id: str | int,
    token: str,
    base: str,
    user_id: int,
) -> bool:
    """
    When a stored chat_id no longer resolves ("chat not found"), try to find the
    channel by its stored @username, persist the new chat_id, and re-run the
    membership check against it. Returns the refreshed membership result
    (fail-open on any further configuration error).
    """
    try:
        async with AsyncSessionLocal() as db:
            res = await db.execute(select(BotSettings).where(BotSettings.id == 1))
            st = res.scalar_one_or_none()
        if not st or not st.forced_join_channels:
            return True

        channels = list(st.forced_join_channels)
        target = next(
            (ch for ch in channels if str(ch.get("chat_id")) == str(stale_chat_id)),
            None,
        )
        if not target:
            return True
        username = target.get("username")
        if not username:
            logger.warning(
                f"Channel '{target.get('title')}' has a stale chat_id and no username "
                f"to re-resolve — remove and re-add it in the dashboard."
            )
            return True

        async with httpx.AsyncClient(timeout=8.0) as client:
            chat_resp = await client.get(
                f"{base}/bot{token}/getChat", params={"chat_id": f"@{username.lstrip('@')}"}
            )
            chat_data = chat_resp.json()
            if not chat_data.get("ok"):
                logger.warning(
                    f"Could not re-resolve @{username}: {chat_data.get('description')} — "
                    f"the bot may have been removed from the channel."
                )
                return True

            new_chat_id = chat_data["result"]["id"]
            if str(new_chat_id) == str(stale_chat_id):
                return True

            # Persist the healed chat_id in the channels config.
            for ch in channels:
                if str(ch.get("chat_id")) == str(stale_chat_id):
                    ch["chat_id"] = str(new_chat_id)
                    ch["last_healed_at"] = datetime.datetime.utcnow().isoformat()
            st.forced_join_channels = channels
            st.updated_at = datetime.datetime.utcnow()
            await db.commit()
            logger.info(
                f"Healed stale forced-join chat_id {stale_chat_id} -> {new_chat_id} "
                f"for @{username}."
            )

            # Retry the membership check against the healed chat_id.
            member_resp = await client.get(
                f"{base}/bot{token}/getChatMember",
                params={"chat_id": new_chat_id, "user_id": user_id},
            )
            m = member_resp.json()
            if m.get("ok"):
                status = m["result"].get("status")
                if status in ("creator", "administrator", "member"):
                    _set_redis_fjoin_cache(user_id, new_chat_id, ttl_sec=900)
                    return True
                if status == "restricted" and m["result"].get("is_member") is True:
                    return True
                return False
            logger.warning(
                f"Membership check after heal failed: {m.get('description')} — "
                f"is the bot still an administrator of @{username}?"
            )
            return True  # config error — don't punish the user
    except Exception as e:
        logger.warning(f"Stale chat_id heal failed: {e}")
        return True


async def get_unjoined_channels(
    user_id: int,
    channels: List[Dict[str, Any]],
    bot_token: str,
    endpoint: str = "https://api.telegram.org",
) -> List[Dict[str, Any]]:
    """Check all required channels and return only those the user has NOT joined."""
    unjoined = []
    for ch in channels:
        chat_id = ch.get("chat_id")
        if not chat_id:
            continue
        is_member = await check_user_channel_membership(
            user_id=user_id,
            chat_id=chat_id,
            bot_token=bot_token,
            endpoint=endpoint,
            channel_title=ch.get("title"),
            invite_link=ch.get("invite_link"),
        )
        if not is_member:
            unjoined.append(ch)
    return unjoined


async def get_forced_join_stats(db: AsyncSession) -> Dict[str, Any]:
    """Retrieve aggregate statistics for forced join."""
    st_res = await db.execute(select(BotSettings).where(BotSettings.id == 1))
    st = st_res.scalar_one_or_none()
    channels = list(st.forced_join_channels or []) if st else []

    total_logs = (await db.execute(select(func.count(ForcedJoinVerificationLog.id)))).scalar() or 0
    unique_users = (await db.execute(select(func.count(func.distinct(ForcedJoinVerificationLog.user_id))))).scalar() or 0

    return {
        "is_enabled": bool(st.forced_join_enabled) if st else False,
        "bot_token_set": bool(st.forced_join_bot_token) if st else False,
        "endpoint": st.forced_join_api_endpoint if st else "https://api.telegram.org",
        "channels_count": len(channels),
        "total_verifications": total_logs,
        "unique_verified_users": unique_users,
        "channels": channels,
    }


async def list_forced_join_logs(
    db: AsyncSession,
    limit: int = 50,
    offset: int = 0,
) -> Tuple[List[Dict[str, Any]], int]:
    """Retrieve recent verification logs joined with user details."""
    total = (await db.execute(select(func.count(ForcedJoinVerificationLog.id)))).scalar() or 0

    q = (
        select(ForcedJoinVerificationLog, BotUser)
        .outerjoin(BotUser, ForcedJoinVerificationLog.user_id == BotUser.user_id)
        .order_by(desc(ForcedJoinVerificationLog.verified_at))
        .offset(offset)
        .limit(limit)
    )
    res = await db.execute(q)
    rows = res.all()

    output = []
    for log, user in rows:
        output.append({
            "id": log.id,
            "user_id": log.user_id,
            "first_name": user.first_name if user else "",
            "username": user.username if user else "",
            "chat_id": log.chat_id,
            "channel_title": log.channel_title,
            "invite_link": log.invite_link,
            "verified_at": log.verified_at.isoformat() if log.verified_at else None,
        })
    return output, total

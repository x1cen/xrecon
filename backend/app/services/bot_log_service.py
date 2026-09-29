"""
High-performance audit and activity logging service for Telegram Bot users.
Logs search queries, coin transactions, gift codes, referral rewards, and admin actions.
Dispatches async DB writes via background tasks to guarantee zero latency overhead on bot searches.
"""
import asyncio
import datetime
import logging
from typing import Optional, Dict, Any, List, Tuple
from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import AsyncSessionLocal
from app.db.models import BotActivityLog

logger = logging.getLogger("xrecon.bot_log")


async def log_bot_activity_async(
    user_id: int,
    activity_type: str,
    details: Optional[Dict[str, Any]] = None,
) -> None:
    """Persist a single bot user activity log record to PostgreSQL."""
    try:
        async with AsyncSessionLocal() as db:
            record = BotActivityLog(
                user_id=user_id,
                activity_type=activity_type,
                details=details or {},
                created_at=datetime.datetime.utcnow(),
            )
            db.add(record)
            await db.commit()
    except Exception as e:
        logger.warning(f"Failed to record BotActivityLog for user {user_id} ({activity_type}): {e}")


def log_bot_activity(
    user_id: int,
    activity_type: str,
    details: Optional[Dict[str, Any]] = None,
) -> None:
    """
    Non-blocking, fire-and-forget activity logger.
    Dispatches to the running asyncio loop so bot execution is never delayed.
    """
    try:
        loop = asyncio.get_running_loop()
        loop.create_task(log_bot_activity_async(user_id, activity_type, details))
    except RuntimeError:
        # If no running loop in current thread, run synchronously in background
        asyncio.run(log_bot_activity_async(user_id, activity_type, details))


async def list_bot_activities(
    db: AsyncSession,
    user_id: Optional[int] = None,
    activity_type: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
) -> Tuple[List[BotActivityLog], int]:
    """Retrieve paginated audit logs with optional filters by user_id and activity_type."""
    q = select(BotActivityLog)
    count_q = select(func.count(BotActivityLog.id))

    if user_id:
        q = q.where(BotActivityLog.user_id == user_id)
        count_q = count_q.where(BotActivityLog.user_id == user_id)

    if activity_type:
        q = q.where(BotActivityLog.activity_type == activity_type)
        count_q = count_q.where(BotActivityLog.activity_type == activity_type)

    total = (await db.execute(count_q)).scalar() or 0
    q = q.order_by(desc(BotActivityLog.created_at)).offset(offset).limit(limit)

    res = await db.execute(q)
    logs = res.scalars().all()
    return list(logs), total

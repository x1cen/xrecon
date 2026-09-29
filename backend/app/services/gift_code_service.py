"""
Gift Code Service for XRecon Telegram Bot.
Handles generation, redemption, validation, and administration of gift codes.
"""
import datetime
import random
import string
from typing import Optional, Tuple, Dict, Any, List
from sqlalchemy import select, update, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import GiftCode, GiftCodeRedemption, BotUser


def generate_random_code(prefix: str = "XRC", length: int = 8) -> str:
    """Generate a random alphanumeric promo code like XRC-ABCD1234."""
    chars = string.ascii_uppercase + string.digits
    rand = "".join(random.choices(chars, k=length))
    return f"{prefix}-{rand}" if prefix else rand


async def redeem_gift_code(
    db: AsyncSession,
    code_str: str,
    user_id: int,
) -> Tuple[bool, str, int]:
    """
    Validate and redeem a gift code for a user.
    Returns:
        (success: bool, message_key_or_error: str, coins_awarded: int)
    """
    clean_code = (code_str or "").strip().upper()
    if not clean_code:
        return False, "gift_code_invalid", 0

    # 1. Fetch gift code
    res = await db.execute(select(GiftCode).where(GiftCode.code == clean_code))
    code_obj = res.scalar_one_or_none()
    if not code_obj:
        return False, "gift_code_not_found", 0

    # 2. Check active
    if not code_obj.is_active:
        return False, "gift_code_inactive", 0

    # 3. Check expiration
    now = datetime.datetime.utcnow()
    if code_obj.expires_at and code_obj.expires_at < now:
        return False, "gift_code_expired", 0

    # 4. Check max uses
    if code_obj.max_uses is not None and code_obj.used_count >= code_obj.max_uses:
        return False, "gift_code_exhausted", 0

    # 5. Check allowed user IDs
    if code_obj.allowed_user_ids:
        allowed_list = [int(u) for u in code_obj.allowed_user_ids if str(u).isdigit()]
        if allowed_list and user_id not in allowed_list:
            return False, "gift_code_not_eligible", 0

    # 6. Cheap pre-check for the common case (the authoritative guard is the
    # unique index + commit handling below — this read only saves wasted writes).
    redemption_res = await db.execute(
        select(GiftCodeRedemption.id).where(
            GiftCodeRedemption.code_id == code_obj.id,
            GiftCodeRedemption.user_id == user_id,
        )
    )
    if redemption_res.scalar_one_or_none() is not None:
        return False, "gift_code_already_redeemed", 0

    # 7. Apply redemption atomically:
    # - Conditional UPDATE on used_count guards max_uses under concurrency.
    # - Unique index uq_gift_redemption_code_user guards double redemption by
    #   the same user (IntegrityError on commit -> friendly message). Claim and
    #   insert share one transaction, so the rollback also releases the count.
    claim = await db.execute(
        update(GiftCode)
        .where(
            GiftCode.id == code_obj.id,
            GiftCode.max_uses.is_(None) | (GiftCode.used_count < GiftCode.max_uses),
        )
        .values(used_count=GiftCode.used_count + 1)
    )
    if claim.rowcount == 0:
        await db.rollback()
        return False, "gift_code_exhausted", 0

    redemption = GiftCodeRedemption(
        code_id=code_obj.id,
        user_id=user_id,
        coins_awarded=code_obj.coins,
        redeemed_at=now,
    )
    db.add(redemption)

    # Award coins to BotUser atomically (insert-if-missing keeps the same
    # semantics as before for users who redeem before /start).
    user_res = await db.execute(select(BotUser).where(BotUser.user_id == user_id))
    bot_user = user_res.scalar_one_or_none()
    if bot_user:
        await db.execute(
            update(BotUser)
            .where(BotUser.user_id == user_id)
            .values(
                coins=BotUser.coins + code_obj.coins,
                last_active_at=now,
            )
        )
        new_balance_res = await db.execute(
            select(BotUser.coins).where(BotUser.user_id == user_id)
        )
        new_balance = new_balance_res.scalar_one_or_none() or 0
    else:
        # User not yet in DB, create initial entry
        bot_user = BotUser(
            user_id=user_id,
            coins=100 + code_obj.coins,
            has_started=True,
            created_at=now,
            last_active_at=now,
        )
        db.add(bot_user)
        new_balance = bot_user.coins

    try:
        await db.commit()
    except Exception as e:
        # Unique index violation => this user already redeemed the code.
        # The claim UPDATE shares this transaction, so rollback also releases
        # the used_count reservation.
        await db.rollback()
        if "uq_gift_redemption" in str(e).lower() or "unique" in str(e).lower():
            return False, "gift_code_already_redeemed", 0
        raise

    from app.services.bot_log_service import log_bot_activity
    log_bot_activity(
        user_id=user_id,
        activity_type="gift_code",
        details={
            "code": code_obj.code,
            "coins": code_obj.coins,
            "balance_after": new_balance,
        },
    )
    return True, "gift_code_success", code_obj.coins


async def list_gift_codes(
    db: AsyncSession,
    search: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
) -> Tuple[List[GiftCode], int]:
    """List all gift codes with pagination and optional search."""
    q = select(GiftCode)
    count_q = select(func.count(GiftCode.id))

    if search:
        search_filter = f"%{search.strip().upper()}%"
        q = q.where(GiftCode.code.ilike(search_filter) | GiftCode.note.ilike(f"%{search.strip()}%"))
        count_q = count_q.where(GiftCode.code.ilike(search_filter) | GiftCode.note.ilike(f"%{search.strip()}%"))

    q = q.order_by(desc(GiftCode.created_at)).offset(offset).limit(limit)

    total_res = await db.execute(count_q)
    total = total_res.scalar() or 0

    res = await db.execute(q)
    codes = res.scalars().all()
    return list(codes), total


async def get_gift_code_redemptions(
    db: AsyncSession,
    code_id: int,
    limit: int = 100,
    offset: int = 0,
) -> Tuple[List[Dict[str, Any]], int]:
    """Get redemptions for a specific gift code joined with bot user info."""
    count_q = select(func.count(GiftCodeRedemption.id)).where(GiftCodeRedemption.code_id == code_id)
    total = (await db.execute(count_q)).scalar() or 0

    q = (
        select(GiftCodeRedemption, BotUser)
        .outerjoin(BotUser, GiftCodeRedemption.user_id == BotUser.user_id)
        .where(GiftCodeRedemption.code_id == code_id)
        .order_by(desc(GiftCodeRedemption.redeemed_at))
        .offset(offset)
        .limit(limit)
    )
    res = await db.execute(q)
    rows = res.all()

    output = []
    for redemption, user in rows:
        output.append({
            "id": redemption.id,
            "user_id": redemption.user_id,
            "first_name": user.first_name if user else "",
            "username": user.username if user else "",
            "coins_awarded": redemption.coins_awarded,
            "redeemed_at": redemption.redeemed_at.isoformat() if redemption.redeemed_at else None,
        })
    return output, total

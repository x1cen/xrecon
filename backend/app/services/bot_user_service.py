"""
Bot user account, wallet, coin balance, and referral service for XRecon Telegram Bot.
"""
import datetime
import logging
from typing import Optional, Tuple, Dict, Any, List
from sqlalchemy import select, update
from app.db.session import AsyncSessionLocal
from app.db.models import BotUser, BotReferral, BotSettings

logger = logging.getLogger("xrecon.bot_user")


async def get_bot_user(user_id: int) -> Optional[BotUser]:
    """Retrieve existing bot user if already registered in Postgres."""
    async with AsyncSessionLocal() as db:
        res = await db.execute(select(BotUser).where(BotUser.user_id == user_id))
        return res.scalar_one_or_none()


async def get_or_create_bot_user(
    user_id: int,
    first_name: str = "",
    username: Optional[str] = None,
    inviter_id: Optional[int] = None,
) -> Tuple[BotUser, bool]:
    """
    Retrieve existing bot user or register a new user.
    Returns (user, is_brand_new_first_time).
    """
    async with AsyncSessionLocal() as db:
        res = await db.execute(select(BotUser).where(BotUser.user_id == user_id))
        user = res.scalar_one_or_none()

        if user:
            # Existing user - update activity and return
            user.last_active_at = datetime.datetime.utcnow()
            if first_name:
                user.first_name = first_name
            if username:
                user.username = username
            await db.commit()
            await db.refresh(user)
            return user, False

        # Brand new user! Fetch initial welcome bonus from BotSettings
        settings_res = await db.execute(select(BotSettings).where(BotSettings.id == 1))
        b_settings = settings_res.scalar_one_or_none()
        initial_coins = b_settings.initial_user_coins if b_settings else 100

        # Validate inviter: cannot invite oneself, and inviter must exist or be non-zero
        valid_inviter = None
        if inviter_id and inviter_id != user_id:
            inviter_res = await db.execute(select(BotUser).where(BotUser.user_id == inviter_id))
            if inviter_res.scalar_one_or_none():
                valid_inviter = inviter_id

        new_user = BotUser(
            user_id=user_id,
            first_name=first_name or "",
            username=username,
            coins=initial_coins,
            total_spent_coins=0,
            invited_by=valid_inviter,
            referral_count=0,
            lang="fa",
            has_started=False,  # Becomes True after solving first captcha/forced join
        )
        db.add(new_user)

        if valid_inviter:
            reward = b_settings.referral_reward_coins if b_settings else 10
            ref = BotReferral(
                inviter_id=valid_inviter,
                invited_user_id=user_id,
                reward_coins=reward,
                status="pending",
            )
            db.add(ref)

        await db.commit()
        await db.refresh(new_user)
        return new_user, True


async def has_pending_referral(user_id: int) -> bool:
    """Check if the user has a pending referral awaiting captcha / forced-join verification."""
    async with AsyncSessionLocal() as db:
        res = await db.execute(
            select(BotReferral.id).where(
                BotReferral.invited_user_id == user_id,
                BotReferral.status == "pending",
            )
        )
        return res.scalar_one_or_none() is not None


async def complete_referral_reward(user_id: int) -> Optional[Tuple[int, int, int]]:
    """
    Called when a new user successfully solves the captcha and verifies forced join.
    Marks the user as has_started=True.
    If they were invited by someone, awards the referral reward to the inviter.

    The pending->completed flip is an atomic conditional UPDATE so concurrent
    captcha completions can never double-award the inviter.
    Returns (inviter_id, reward_coins, inviter_new_balance) if rewarded, else None.
    """
    async with AsyncSessionLocal() as db:
        res = await db.execute(select(BotUser).where(BotUser.user_id == user_id))
        user = res.scalar_one_or_none()
        if not user:
            return None

        user.has_started = True

        if not user.invited_by:
            await db.commit()
            return None

        # Find the pending referral (read-only peek for inviter/reward values)
        ref_res = await db.execute(
            select(BotReferral).where(
                BotReferral.invited_user_id == user_id,
                BotReferral.status == "pending",
            )
        )
        ref = ref_res.scalar_one_or_none()
        if not ref:
            await db.commit()
            return None

        inviter_id = ref.inviter_id
        reward = ref.reward_coins

        # Atomically claim the referral (only one concurrent caller wins)
        claim = await db.execute(
            update(BotReferral)
            .where(BotReferral.id == ref.id, BotReferral.status == "pending")
            .values(status="completed", completed_at=datetime.datetime.utcnow())
        )
        if claim.rowcount == 0:
            await db.commit()
            return None

        # Atomically credit the inviter
        award = await db.execute(
            update(BotUser)
            .where(BotUser.user_id == inviter_id)
            .values(
                coins=BotUser.coins + reward,
                referral_count=BotUser.referral_count + 1,
            )
        )
        if award.rowcount == 0:
            await db.commit()
            return None

        new_balance_res = await db.execute(
            select(BotUser.coins).where(BotUser.user_id == inviter_id)
        )
        new_balance = new_balance_res.scalar_one_or_none() or 0

        await db.commit()

        from app.services.bot_log_service import log_bot_activity
        log_bot_activity(
            user_id=inviter_id,
            activity_type="referral_reward",
            details={
                "invited_user_id": user_id,
                "reward_coins": reward,
                "balance_after": new_balance,
            },
        )
        return inviter_id, reward, new_balance


async def get_user_coins(user_id: int) -> int:
    """Retrieve current coin balance of a user."""
    async with AsyncSessionLocal() as db:
        res = await db.execute(select(BotUser.coins).where(BotUser.user_id == user_id))
        val = res.scalar_one_or_none()
        return val if val is not None else 0


async def deduct_search_cost(user_id: int, cost: int) -> Tuple[bool, int]:
    """
    Deduct search cost from user's coin balance.
    Returns (success, remaining_balance).
    If balance < cost, returns (False, current_balance).

    Atomic: a single conditional UPDATE ... WHERE coins >= cost guards against
    concurrent searches overdrawing the wallet (check-then-act race).
    """
    if cost <= 0:
        bal = await get_user_coins(user_id)
        return True, bal

    async with AsyncSessionLocal() as db:
        res = await db.execute(
            update(BotUser)
            .where(BotUser.user_id == user_id, BotUser.coins >= cost)
            .values(
                coins=BotUser.coins - cost,
                total_spent_coins=BotUser.total_spent_coins + cost,
            )
        )
        await db.commit()

        if res.rowcount == 0:
            # Insufficient balance (or unknown user) — nothing was deducted.
            bal = await get_user_coins(user_id)
            return False, bal

        bal = await get_user_coins(user_id)
        return True, bal


async def calculate_query_cost(dataset_id: str, settings: BotSettings, display_cols: List[str]) -> int:
    """
    Calculate search cost based on visible/display fields in this dataset.
    The cost is the sum of coin costs of all fields shown to the user in results.
    Default cost per field is settings.default_field_cost (default: 5 coins).
    """
    costs_map = (settings.dataset_field_costs or {}).get(dataset_id, {})
    default_cost = settings.default_field_cost if settings.default_field_cost is not None else 5

    total = 0
    for col in display_cols:
        total += int(costs_map.get(col, default_cost))
    return max(0, total)

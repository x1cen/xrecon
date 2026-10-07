"""
Payment service for XRecon: OxaPay-powered coin packages.

Covers package listing, invoice creation, webhook/status processing with
idempotent coin granting, admin cancellation, OxaPay status re-sync, and the
dashboard analytics aggregations.
"""
import datetime
import logging
import secrets
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import desc, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings as app_settings
from app.db.models import (
    BotUser,
    PaymentPackage,
    PaymentSettings,
    PaymentTransaction,
)
from app.services.oxapay_service import OxapayError, create_invoice, get_payment
from app.services.bot_log_service import log_bot_activity

logger = logging.getLogger("xrecon.payments")

# Statuses that still allow a transaction to change (webhook updates / cancel).
OPEN_STATUSES = {"pending", "new", "waiting", "paying"}
# Statuses that credit coins — granting is guarded so it happens exactly once.
PAID_STATUSES = {"paid", "manual_accept"}
CANCELABLE_STATUSES = OPEN_STATUSES
DEFAULT_INVOICE_LIFETIME_MINUTES = 60


def normalize_status(status: Optional[str]) -> str:
    """Normalize OxaPay status casing ('Paid'/'PAID' -> 'paid')."""
    return (status or "").strip().lower()


async def get_payment_settings(db: AsyncSession) -> PaymentSettings:
    """Fetch (or lazily create) the singleton OxaPay settings row."""
    res = await db.execute(select(PaymentSettings).where(PaymentSettings.id == 1))
    ps = res.scalar_one_or_none()
    if not ps:
        ps = PaymentSettings(id=1)
        db.add(ps)
        await db.commit()
        await db.refresh(ps)
    return ps


def get_webhook_url(ps: Optional[PaymentSettings] = None) -> str:
    """
    Build the public callback_url sent to OxaPay. Uses the panel-configured
    base URL, falling back to PUBLIC_API_BASE_URL from .env.
    """
    base = (ps.callback_base_url if ps else "") or app_settings.PUBLIC_API_BASE_URL or ""
    base = base.strip().rstrip("/")
    if not base:
        return ""
    return f"{base}/api/v1/payments/webhook"


async def list_active_packages(db: AsyncSession) -> List[PaymentPackage]:
    """Packages offered to bot users (active only, admin sort order first)."""
    res = await db.execute(
        select(PaymentPackage)
        .where(PaymentPackage.is_active == True)  # noqa: E712
        .order_by(PaymentPackage.sort_order.asc(), PaymentPackage.id.asc())
    )
    return list(res.scalars().all())


async def get_transaction(db: AsyncSession, tx_id: int) -> Optional[PaymentTransaction]:
    res = await db.execute(select(PaymentTransaction).where(PaymentTransaction.id == tx_id))
    return res.scalar_one_or_none()


async def get_transaction_by_order_id(
    db: AsyncSession, order_id: str
) -> Optional[PaymentTransaction]:
    res = await db.execute(select(PaymentTransaction).where(PaymentTransaction.order_id == order_id))
    return res.scalar_one_or_none()


async def _grant_coins(db: AsyncSession, user_id: int, coins: int) -> int:
    """
    Credit coins to a bot user atomically; insert-if-missing keeps parity with
    gift-code redemptions for users who purchase before /start.
    Returns the new balance.
    """
    now = datetime.datetime.utcnow()
    res = await db.execute(
        update(BotUser)
        .where(BotUser.user_id == user_id)
        .values(coins=BotUser.coins + coins, last_active_at=now)
    )
    if res.rowcount == 0:
        db.add(BotUser(user_id=user_id, coins=max(0, coins), has_started=False, created_at=now))
        await db.flush()
        return coins

    bal_res = await db.execute(select(BotUser.coins).where(BotUser.user_id == user_id))
    return bal_res.scalar_one_or_none() or 0


def _trim_meta(payload: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Keep only the useful subset of an OxaPay webhook/status payload."""
    if not isinstance(payload, dict):
        return None
    txs = []
    for tx in payload.get("txs") or []:
        if isinstance(tx, dict):
            txs.append(
                {
                    "tx_hash": tx.get("tx_hash"),
                    "network": tx.get("network"),
                    "amount": tx.get("amount"),
                    "currency": tx.get("currency"),
                    "status": tx.get("status"),
                    "date": tx.get("date"),
                }
            )
    return {
        "status": payload.get("status"),
        "type": payload.get("type"),
        "amount": payload.get("amount"),
        "currency": payload.get("currency"),
        "order_id": payload.get("order_id"),
        "date": payload.get("date"),
        "txs": txs,
    }


async def process_payment_result(
    db: AsyncSession,
    tx: PaymentTransaction,
    status: str,
    paid_amount: Optional[float] = None,
    meta: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Apply a payment status change (webhook or manual re-sync).

    - paid/manual_accept: atomically flip to paid (exactly once) and credit
      the package coins. A 'paid' webhook always wins, even over a local
      admin cancel — the payer's money is real.
    - anything else: recorded on the transaction only while it is still open.
    """
    norm = normalize_status(status)
    now = datetime.datetime.utcnow()

    if norm in PAID_STATUSES:
        claim = await db.execute(
            update(PaymentTransaction)
            .where(
                PaymentTransaction.id == tx.id,
                PaymentTransaction.status.not_in(PAID_STATUSES),
            )
            .values(
                status="paid",
                paid_amount=paid_amount if paid_amount is not None else tx.amount,
                paid_at=now,
                meta=meta,
                updated_at=now,
            )
        )
        if claim.rowcount == 0:
            return {"granted": False, "status": "paid", "balance": None, "already_paid": True}

        balance = await _grant_coins(db, tx.user_id, tx.coins)
        log_bot_activity(
            user_id=tx.user_id,
            activity_type="payment",
            details={
                "event": "payment_paid",
                "tx_id": tx.id,
                "order_id": tx.order_id,
                "track_id": tx.track_id,
                "package": tx.package_name,
                "coins": tx.coins,
                "amount": tx.amount,
                "currency": tx.currency,
                "balance_after": balance,
            },
        )
        await db.commit()
        return {"granted": True, "status": "paid", "balance": balance, "already_paid": False}

    # Non-paid status: only meaningful while the transaction is still open.
    res = await db.execute(
        update(PaymentTransaction)
        .where(PaymentTransaction.id == tx.id, PaymentTransaction.status.in_(OPEN_STATUSES))
        .values(status=norm or "pending", meta=meta, updated_at=now)
    )
    await db.commit()
    if res.rowcount == 0:
        return {"granted": False, "status": tx.status, "balance": None, "already_final": True}
    return {"granted": False, "status": norm or "pending", "balance": None, "already_final": False}


async def create_package_invoice(
    db: AsyncSession,
    user_id: int,
    package: PaymentPackage,
    bot_username: Optional[str] = None,
) -> Tuple[Optional[PaymentTransaction], Optional[str]]:
    """
    Create a pending transaction and a hosted OxaPay payment link for a package.

    Returns (transaction, None) on success or (None, error_message) on failure.
    """
    ps = await get_payment_settings(db)
    if not ps.is_enabled:
        return None, "payments_disabled"
    if not (ps.merchant_api_key or "").strip():
        return None, "payments_not_configured"

    currency = (package.currency or ps.currency or "USD").strip() or "USD"
    order_id = f"XR{user_id}-{secrets.token_hex(5)}"
    webhook_url = get_webhook_url(ps)
    return_url = (ps.return_url or "").strip()
    if not return_url and bot_username:
        return_url = f"https://t.me/{bot_username}?start=pay_{order_id}"

    tx = PaymentTransaction(
        order_id=order_id,
        user_id=user_id,
        package_id=package.id,
        package_name=package.name,
        coins=package.coins,
        amount=package.price,
        currency=currency,
        status="pending",
    )
    db.add(tx)
    await db.flush()  # assign tx.id before the external call

    try:
        data = await create_invoice(
            api_key=ps.merchant_api_key.strip(),
            amount=tx.amount,
            currency=currency,
            order_id=order_id,
            callback_url=webhook_url or None,
            return_url=return_url or None,
            description=f"XRecon coins: {package.name} ({package.coins} coins)",
            lifetime=DEFAULT_INVOICE_LIFETIME_MINUTES,
            sandbox=bool(ps.sandbox),
        )
    except OxapayError as e:
        await db.rollback()
        logger.warning(f"Invoice creation failed for user {user_id}: {e.message}")
        return None, e.message

    tx.track_id = str(data.get("track_id") or "") or None
    tx.payment_url = data.get("payment_url") or None
    expired_at = data.get("expired_at")
    if isinstance(expired_at, (int, float)):
        tx.expires_at = datetime.datetime.utcfromtimestamp(expired_at)
    await db.commit()

    log_bot_activity(
        user_id=user_id,
        activity_type="payment",
        details={
            "event": "invoice_created",
            "tx_id": tx.id,
            "order_id": order_id,
            "track_id": tx.track_id,
            "package": package.name,
            "coins": package.coins,
            "amount": tx.amount,
            "currency": currency,
        },
    )
    return tx, None


async def cancel_transaction(
    db: AsyncSession, tx: PaymentTransaction, admin_user_id: Optional[int]
) -> bool:
    """
    Locally cancel an open transaction (the OxaPay link itself simply expires
    when its lifetime ends). Paid transactions can never be canceled.
    """
    if normalize_status(tx.status) not in CANCELABLE_STATUSES:
        return False
    now = datetime.datetime.utcnow()
    res = await db.execute(
        update(PaymentTransaction)
        .where(PaymentTransaction.id == tx.id, PaymentTransaction.status.in_(CANCELABLE_STATUSES))
        .values(status="canceled", canceled_by=admin_user_id, updated_at=now)
    )
    await db.commit()
    if res.rowcount:
        log_bot_activity(
            user_id=tx.user_id,
            activity_type="payment",
            details={
                "event": "payment_canceled",
                "tx_id": tx.id,
                "order_id": tx.order_id,
                "canceled_by": admin_user_id,
            },
        )
    return res.rowcount > 0


async def resync_transaction(db: AsyncSession, tx: PaymentTransaction) -> Dict[str, Any]:
    """
    Pull the authoritative status from OxaPay (GET /payment/{track_id}) and
    apply it — the fallback path when webhooks cannot reach this server.
    """
    ps = await get_payment_settings(db)
    if not (ps.merchant_api_key or "").strip() or not tx.track_id:
        return {"ok": False, "error": "not_configured"}

    try:
        data = await get_payment(ps.merchant_api_key.strip(), tx.track_id)
    except OxapayError as e:
        return {"ok": False, "error": e.message}

    result = await process_payment_result(
        db, tx, normalize_status(data.get("status")), paid_amount=data.get("amount"), meta=_trim_meta(data)
    )
    return {"ok": True, "result": result}


async def list_transactions(
    db: AsyncSession,
    *,
    status: Optional[str] = None,
    user_id: Optional[int] = None,
    search: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
) -> Tuple[List[Dict[str, Any]], int]:
    """Paginated transaction list joined with bot user info for the dashboard."""
    q = select(PaymentTransaction, BotUser).outerjoin(
        BotUser, PaymentTransaction.user_id == BotUser.user_id
    )
    count_q = select(func.count(PaymentTransaction.id))

    conditions = []
    if status and status != "all":
        if status == "open":
            conditions.append(PaymentTransaction.status.in_(OPEN_STATUSES))
        elif status == "completed":
            conditions.append(PaymentTransaction.status.in_(PAID_STATUSES))
        else:
            conditions.append(PaymentTransaction.status == status)
    if user_id:
        conditions.append(PaymentTransaction.user_id == user_id)
    if search:
        s = f"%{search.strip()}%"
        conditions.append(
            PaymentTransaction.order_id.ilike(s)
            | PaymentTransaction.track_id.ilike(s)
            | PaymentTransaction.package_name.ilike(s)
        )
    for cond in conditions:
        q = q.where(cond)
        count_q = count_q.where(cond)

    total = (await db.execute(count_q)).scalar() or 0
    q = q.order_by(desc(PaymentTransaction.id)).offset(offset).limit(limit)
    rows = (await db.execute(q)).all()

    items = []
    for tx, user in rows:
        items.append(
            {
                "id": tx.id,
                "order_id": tx.order_id,
                "track_id": tx.track_id,
                "user_id": tx.user_id,
                "user_first_name": (user.first_name or "") if user else "",
                "user_username": (user.username or "") if user else "",
                "package_id": tx.package_id,
                "package_name": tx.package_name,
                "coins": tx.coins,
                "amount": tx.amount,
                "currency": tx.currency,
                "status": tx.status,
                "payment_url": tx.payment_url,
                "paid_amount": tx.paid_amount,
                "canceled_by": tx.canceled_by,
                "meta": tx.meta,
                "created_at": tx.created_at.isoformat() if tx.created_at else None,
                "paid_at": tx.paid_at.isoformat() if tx.paid_at else None,
                "expires_at": tx.expires_at.isoformat() if tx.expires_at else None,
            }
        )
    return items, total


async def list_user_transactions(
    db: AsyncSession, user_id: int, limit: int = 10
) -> List[PaymentTransaction]:
    """Most recent transactions of one bot user (bot-side history view)."""
    res = await db.execute(
        select(PaymentTransaction)
        .where(PaymentTransaction.user_id == user_id)
        .order_by(desc(PaymentTransaction.id))
        .limit(limit)
    )
    return list(res.scalars().all())


async def get_payment_stats(db: AsyncSession, days: int = 30) -> Dict[str, Any]:
    """Aggregations powering the dashboard overview tab."""
    paid_cond = PaymentTransaction.status.in_(PAID_STATUSES)
    open_cond = PaymentTransaction.status.in_(OPEN_STATUSES)
    now = datetime.datetime.utcnow()
    since = now - datetime.timedelta(days=days)

    totals_res = await db.execute(
        select(
            func.coalesce(func.sum(PaymentTransaction.amount).filter(paid_cond), 0.0),
            func.count(PaymentTransaction.id).filter(paid_cond),
            func.count(PaymentTransaction.id).filter(open_cond),
            func.coalesce(func.sum(PaymentTransaction.coins).filter(paid_cond), 0),
            func.count(func.distinct(PaymentTransaction.user_id)).filter(paid_cond),
            func.count(PaymentTransaction.id),
        )
    )
    revenue, paid_count, open_count, coins_sold, unique_buyers, total_count = totals_res.one()

    status_res = await db.execute(
        select(PaymentTransaction.status, func.count(PaymentTransaction.id)).group_by(
            PaymentTransaction.status
        )
    )
    status_counts = [
        {"status": s or "pending", "count": c} for s, c in status_res.all()
    ]

    # Revenue recognized on the day the payment completed.
    revenue_res = await db.execute(
        select(
            func.date(PaymentTransaction.paid_at),
            func.sum(PaymentTransaction.amount),
            func.count(PaymentTransaction.id),
        )
        .where(paid_cond, PaymentTransaction.paid_at >= since)
        .group_by(func.date(PaymentTransaction.paid_at))
    )
    revenue_by_day = {str(d): {"revenue": float(a or 0), "paid": int(c)} for d, a, c in revenue_res.all()}

    created_res = await db.execute(
        select(
            func.date(PaymentTransaction.created_at),
            func.count(PaymentTransaction.id),
        )
        .where(PaymentTransaction.created_at >= since)
        .group_by(func.date(PaymentTransaction.created_at))
    )
    created_by_day = {str(d): int(c) for d, c in created_res.all()}

    daily = []
    for i in range(days - 1, -1, -1):
        day = (now - datetime.timedelta(days=i)).strftime("%Y-%m-%d")
        rev = revenue_by_day.get(day, {})
        daily.append(
            {
                "date": day,
                "revenue": rev.get("revenue", 0.0),
                "paid": rev.get("paid", 0),
                "created": created_by_day.get(day, 0),
            }
        )

    pkg_res = await db.execute(
        select(
            PaymentTransaction.package_id,
            PaymentTransaction.package_name,
            func.count(PaymentTransaction.id).filter(paid_cond),
            func.coalesce(func.sum(PaymentTransaction.amount).filter(paid_cond), 0.0),
            func.coalesce(func.sum(PaymentTransaction.coins).filter(paid_cond), 0),
        )
        .group_by(PaymentTransaction.package_id, PaymentTransaction.package_name)
        .order_by(desc(func.sum(PaymentTransaction.amount).filter(paid_cond)))
        .limit(10)
    )
    top_packages = [
        {
            "package_id": pid,
            "name": name,
            "paid_count": int(cnt),
            "revenue": float(rev or 0),
            "coins_sold": int(coins),
        }
        for pid, name, cnt, rev, coins in pkg_res.all()
    ]

    paid_count_int = int(paid_count or 0)
    return {
        "revenue": float(revenue or 0),
        "paid_count": paid_count_int,
        "open_count": int(open_count or 0),
        "canceled_count": next(
            (c["count"] for c in status_counts if c["status"] == "canceled"), 0
        ),
        "expired_count": next(
            (c["count"] for c in status_counts if c["status"] == "expired"), 0
        ),
        "coins_sold": int(coins_sold or 0),
        "unique_buyers": int(unique_buyers or 0),
        "avg_order": (float(revenue or 0) / paid_count_int) if paid_count_int else 0.0,
        "total_count": int(total_count or 0),
        "status_counts": status_counts,
        "daily": daily,
        "top_packages": top_packages,
    }

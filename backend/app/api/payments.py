"""
Payment API endpoints for XRecon Dashboard (OxaPay gateway).

Admin endpoints (superuser-gated): gateway settings + key test, coin package
CRUD, transaction listing / cancel / OxaPay re-sync, and financial stats.

Public endpoint: POST /payments/webhook — OxaPay payment IPN receiver,
authenticated by the HMAC-SHA512 signature of the raw body.
"""
import datetime
import json
import logging
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response, status
from fastapi.responses import PlainTextResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings as app_settings
from app.db.models import PaymentPackage, PaymentTransaction, User
from app.db.session import get_db
from app.api.deps import get_current_superuser
from app.services.admin_log_service import record_admin_action
from app.services.oxapay_service import OxapayError, list_payments, verify_webhook_signature
from app.services.payment_service import (
    cancel_transaction,
    get_payment_settings,
    get_payment_stats,
    get_transaction,
    get_webhook_url,
    list_transactions,
    process_payment_result,
    resync_transaction,
)
from app.schemas.payment import (
    PaymentActionResponse,
    PaymentPackageCreateRequest,
    PaymentPackageResponse,
    PaymentPackageUpdateRequest,
    PaymentSettingsResponse,
    PaymentStatsResponse,
    PaymentTransactionResponse,
    TestOxapayRequest,
    TestOxapayResponse,
    UpdatePaymentSettingsRequest,
)
from app.bot.i18n import t
from app.bot.service import BotStateService

logger = logging.getLogger("xrecon.api.payments")
router = APIRouter(prefix="/payments", tags=["Payments"])


def _mask_secret(value: Optional[str]) -> str:
    v = (value or "").strip()
    if not v:
        return ""
    return f"••••{v[-4:]}"


async def _build_settings_response(db: AsyncSession) -> PaymentSettingsResponse:
    ps = await get_payment_settings(db)
    return PaymentSettingsResponse(
        is_enabled=bool(ps.is_enabled),
        merchant_api_key="",
        merchant_api_key_masked=_mask_secret(ps.merchant_api_key),
        sandbox=bool(ps.sandbox),
        currency=ps.currency or "USD",
        callback_base_url=ps.callback_base_url or "",
        webhook_url=get_webhook_url(ps),
        return_url=ps.return_url or "",
    )


def _package_response(p: PaymentPackage) -> PaymentPackageResponse:
    return PaymentPackageResponse(
        id=p.id,
        name=p.name,
        coins=p.coins,
        price=p.price,
        currency=p.currency,
        description=p.description,
        is_active=bool(p.is_active),
        sort_order=p.sort_order or 0,
        created_at=p.created_at.isoformat() if p.created_at else None,
    )


# ================= GATEWAY SETTINGS =================

@router.get("/settings", response_model=PaymentSettingsResponse)
async def get_settings_endpoint(
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """Retrieve OxaPay gateway settings (secret key masked, never echoed)."""
    return await _build_settings_response(db)


@router.put("/settings", response_model=PaymentSettingsResponse)
async def update_settings_endpoint(
    req: UpdatePaymentSettingsRequest,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """Update OxaPay gateway settings. The API key is write-only."""
    ps = await get_payment_settings(db)

    if req.is_enabled is not None:
        ps.is_enabled = bool(req.is_enabled)
    # Write-only secret: empty/absent keeps the stored key.
    if req.merchant_api_key is not None and req.merchant_api_key.strip():
        ps.merchant_api_key = req.merchant_api_key.strip()
    if req.sandbox is not None:
        ps.sandbox = bool(req.sandbox)
    if req.currency is not None:
        ps.currency = (req.currency or "").strip().upper() or "USD"
    if req.callback_base_url is not None:
        ps.callback_base_url = (req.callback_base_url or "").strip().rstrip("/")
    if req.return_url is not None:
        ps.return_url = (req.return_url or "").strip()

    ps.updated_at = datetime.datetime.utcnow()
    await db.commit()
    await db.refresh(ps)

    await record_admin_action(
        db,
        user_id=current_user.id,
        username=current_user.username,
        action="payment.settings.update",
        target_type="payment_settings",
        target_id=1,
        detail={
            "is_enabled": ps.is_enabled,
            "sandbox": ps.sandbox,
            "currency": ps.currency,
            "key_changed": bool(req.merchant_api_key and req.merchant_api_key.strip()),
        },
    )
    return await _build_settings_response(db)


@router.post("/settings/test", response_model=TestOxapayResponse)
async def test_oxapay_key(
    req: TestOxapayRequest,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """Validate the OxaPay merchant API key with a cheap payment-history probe."""
    key = (req.merchant_api_key or "").strip()
    if not key and req.use_stored:
        ps = await get_payment_settings(db)
        key = (ps.merchant_api_key or "").strip()
    if not key:
        raise HTTPException(status_code=400, detail="Merchant API key is required (none stored).")

    try:
        data = await list_payments(key, page=1, size=1)
    except OxapayError as e:
        return TestOxapayResponse(success=False, message=e.message)

    meta = (data or {}).get("meta") or {}
    total = meta.get("total")
    return TestOxapayResponse(
        success=True,
        message=t("oxapay_key_valid", lang="en"),
        payments_total=int(total) if isinstance(total, (int, float)) else None,
    )


# ================= COIN PACKAGES =================

@router.get("/packages", response_model=list[PaymentPackageResponse])
async def list_packages(
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """List all coin packages (including inactive ones)."""
    res = await db.execute(
        select(PaymentPackage).order_by(PaymentPackage.sort_order.asc(), PaymentPackage.id.asc())
    )
    return [_package_response(p) for p in res.scalars().all()]


@router.post("/packages", response_model=PaymentPackageResponse)
async def create_package(
    req: PaymentPackageCreateRequest,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """Create a buyable coin package."""
    pkg = PaymentPackage(
        name=req.name.strip(),
        coins=req.coins,
        price=req.price,
        currency=(req.currency or "").strip().upper() or None,
        description=(req.description or "").strip() or None,
        is_active=req.is_active,
        sort_order=req.sort_order,
    )
    db.add(pkg)
    await db.commit()
    await db.refresh(pkg)

    await record_admin_action(
        db,
        user_id=current_user.id,
        username=current_user.username,
        action="payment.package.create",
        target_type="payment_package",
        target_id=pkg.id,
        detail={"name": pkg.name, "coins": pkg.coins, "price": pkg.price, "currency": pkg.currency},
    )
    return _package_response(pkg)


@router.put("/packages/{package_id}", response_model=PaymentPackageResponse)
async def update_package(
    package_id: int,
    req: PaymentPackageUpdateRequest,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """Update a coin package. Existing transactions keep their snapshot values."""
    res = await db.execute(select(PaymentPackage).where(PaymentPackage.id == package_id))
    pkg = res.scalar_one_or_none()
    if not pkg:
        raise HTTPException(status_code=404, detail="Package not found.")

    if req.name is not None:
        pkg.name = req.name.strip()
    if req.coins is not None:
        pkg.coins = req.coins
    if req.price is not None:
        pkg.price = req.price
    if "currency" in req.model_fields_set:
        pkg.currency = (req.currency or "").strip().upper() or None
    if "description" in req.model_fields_set:
        pkg.description = (req.description or "").strip() or None
    if req.is_active is not None:
        pkg.is_active = bool(req.is_active)
    if req.sort_order is not None:
        pkg.sort_order = req.sort_order

    await db.commit()
    await db.refresh(pkg)

    await record_admin_action(
        db,
        user_id=current_user.id,
        username=current_user.username,
        action="payment.package.update",
        target_type="payment_package",
        target_id=pkg.id,
        detail={"fields": sorted(req.model_fields_set)},
    )
    return _package_response(pkg)


@router.delete("/packages/{package_id}")
async def delete_package(
    package_id: int,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """Delete a coin package. Historical transactions keep their snapshots."""
    res = await db.execute(select(PaymentPackage).where(PaymentPackage.id == package_id))
    pkg = res.scalar_one_or_none()
    if not pkg:
        raise HTTPException(status_code=404, detail="Package not found.")

    await record_admin_action(
        db,
        user_id=current_user.id,
        username=current_user.username,
        action="payment.package.delete",
        target_type="payment_package",
        target_id=pkg.id,
        detail={"name": pkg.name},
    )
    await db.delete(pkg)
    await db.commit()
    return {"success": True, "deleted_id": package_id}


# ================= TRANSACTIONS =================

@router.get("/transactions", response_model=list[PaymentTransactionResponse])
async def list_transactions_endpoint(
    response: Response,
    status_filter: Optional[str] = Query(None, alias="status"),
    user_id: Optional[int] = Query(None),
    search: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """Paginated transaction list with filters; returns X-Total-Count."""
    items, total = await list_transactions(
        db, status=status_filter, user_id=user_id, search=search, limit=limit, offset=offset
    )
    response.headers["X-Total-Count"] = str(total)
    return [PaymentTransactionResponse(**item) for item in items]


@router.post("/transactions/{tx_id}/cancel", response_model=PaymentActionResponse)
async def cancel_transaction_endpoint(
    tx_id: int,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """Cancel a still-open transaction (paid transactions cannot be canceled)."""
    tx = await get_transaction(db, tx_id)
    if not tx:
        raise HTTPException(status_code=404, detail="Transaction not found.")

    ok = await cancel_transaction(db, tx, admin_user_id=current_user.id)
    await db.refresh(tx)
    if not ok:
        return PaymentActionResponse(
            success=False,
            message=f"Transaction is already final ({tx.status}); only pending payments can be canceled.",
            status=tx.status,
        )

    await record_admin_action(
        db,
        user_id=current_user.id,
        username=current_user.username,
        action="payment.transaction.cancel",
        target_type="payment_transaction",
        target_id=tx.id,
        detail={"order_id": tx.order_id, "user_id": tx.user_id},
    )
    return PaymentActionResponse(success=True, message="Transaction canceled.", status="canceled")


@router.post("/transactions/{tx_id}/refresh", response_model=PaymentActionResponse)
async def refresh_transaction_endpoint(
    tx_id: int,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """Re-sync a transaction's status from the OxaPay API (webhook fallback)."""
    tx = await get_transaction(db, tx_id)
    if not tx:
        raise HTTPException(status_code=404, detail="Transaction not found.")

    result = await resync_transaction(db, tx)
    if not result.get("ok"):
        return PaymentActionResponse(success=False, message=result.get("error"))
    res = result.get("result") or {}

    await record_admin_action(
        db,
        user_id=current_user.id,
        username=current_user.username,
        action="payment.transaction.refresh",
        target_type="payment_transaction",
        target_id=tx.id,
        detail={"status": res.get("status"), "granted": res.get("granted")},
    )
    return PaymentActionResponse(
        success=True,
        status=res.get("status"),
        granted=bool(res.get("granted")),
        message="Coins granted." if res.get("granted") else "Status synchronized.",
    )


@router.get("/stats", response_model=PaymentStatsResponse)
async def get_stats(
    days: int = Query(30, ge=7, le=90),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """Financial overview: revenue, status distribution, daily series, top packages."""
    return await get_payment_stats(db, days=days)


# ================= OXAPAY WEBHOOK (public, HMAC-authenticated) =================

@router.post("/webhook", response_class=PlainTextResponse, include_in_schema=False)
async def oxapay_webhook(
    request: Request,
    hmac_header: Optional[str] = Header(None, alias="HMAC"),
    db: AsyncSession = Depends(get_db),
):
    """
    OxaPay payment IPN receiver. Signed with HMAC-SHA512 of the raw body using
    the merchant API key (`HMAC` header). Must answer 200 with body 'ok'.
    """
    raw_body = await request.body()

    ps = await get_payment_settings(db)
    api_key = (ps.merchant_api_key or "").strip()
    if not api_key:
        logger.warning("OxaPay webhook received but no merchant API key is configured.")
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Payments not configured.")

    if not verify_webhook_signature(raw_body, hmac_header or "", api_key):
        logger.warning("OxaPay webhook rejected: invalid HMAC signature.")
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid signature.")

    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON payload.")

    track_id = str(payload.get("track_id") or "").strip()
    if not track_id:
        return PlainTextResponse("ok")

    res = await db.execute(select(PaymentTransaction).where(PaymentTransaction.track_id == track_id))
    tx = res.scalar_one_or_none()
    if not tx:
        logger.info(f"OxaPay webhook for unknown track_id={track_id} — ignored.")
        return PlainTextResponse("ok")

    from app.services.payment_service import _trim_meta, normalize_status

    result = await process_payment_result(
        db,
        tx,
        normalize_status(payload.get("status")),
        paid_amount=payload.get("amount"),
        meta=_trim_meta(payload),
    )

    if result.get("granted"):
        await _notify_user_payment_success(tx, result.get("balance"))

    return PlainTextResponse("ok")


async def _notify_user_payment_success(tx: PaymentTransaction, balance: Optional[int]) -> None:
    """Best-effort Telegram notification when a purchase completes."""
    try:
        from app.bot.bot_manager import BotManager
        from app.bot.i18n import t

        manager = BotManager.get_instance()
        if not manager.is_running:
            return
        lang = BotStateService.get_user_lang(tx.user_id)
        text = t(
            "payment_success_notify",
            lang=lang,
            package=tx.package_name,
            coins=tx.coins,
            balance=balance if balance is not None else "?",
        )
        await manager.send_admin_dm(tx.user_id, text)
    except Exception as e:
        logger.warning(f"Could not notify user {tx.user_id} about payment success: {e}")

"""
Admin audit trail: persists privileged dashboard actions to admin_audit_logs
and mirrors them into the structured security log. Failures never break the
request path — auditing is best-effort on write errors.
"""

import logging
from typing import Any, Dict, Optional
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models import AdminAuditLog

logger = logging.getLogger("xrecon.api")


async def record_admin_action(
    db: AsyncSession,
    *,
    user_id: Optional[int] = None,
    username: Optional[str] = None,
    action: str,
    target_type: Optional[str] = None,
    target_id: Optional[Any] = None,
    detail: Optional[Dict[str, Any]] = None,
    ip_address: Optional[str] = None,
    status_code: Optional[int] = None,
    commit: bool = True,
) -> None:
    """
    Persist one admin action. Pass commit=False when the caller commits the
    session itself (the row then flushes with the caller's transaction).
    """
    try:
        entry = AdminAuditLog(
            user_id=user_id,
            username=username,
            action=action,
            target_type=target_type,
            target_id=str(target_id) if target_id is not None else None,
            detail=detail,
            ip_address=ip_address,
            status_code=status_code,
        )
        db.add(entry)
        if commit:
            await db.commit()
    except Exception as e:
        logger.warning(f"Failed to persist admin audit log for '{action}': {e}")
        try:
            await db.rollback()
        except Exception:
            pass

    # Mirror to the rotating security log (JSON).
    try:
        from app.logging_config import log_security_event

        log_security_event(
            "admin_action",
            action=action,
            user=username or user_id,
            target=f"{target_type}:{target_id}" if target_type else None,
            ip=ip_address,
            detail=detail,
        )
    except Exception:
        pass


async def list_admin_logs(
    db: AsyncSession,
    *,
    limit: int = 50,
    offset: int = 0,
    action: Optional[str] = None,
    username: Optional[str] = None,
) -> tuple[list[AdminAuditLog], int]:
    """Paginated admin audit log listing for the dashboard viewer."""
    stmt = select(AdminAuditLog)
    if action:
        stmt = stmt.where(AdminAuditLog.action == action.strip())
    if username:
        stmt = stmt.where(AdminAuditLog.username.ilike(f"%{username.strip()}%"))

    total = (
        await db.execute(select(func.count()).select_from(stmt.subquery()))
    ).scalar() or 0

    stmt = (
        stmt.order_by(AdminAuditLog.created_at.desc(), AdminAuditLog.id.desc())
        .limit(limit)
        .offset(offset)
    )
    rows = (await db.execute(stmt)).scalars().all()
    return rows, total

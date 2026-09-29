import asyncio
import os
import glob
import datetime
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, Query, Response, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import settings
from app.db.session import get_db
from app.db.clickhouse import is_clickhouse_available
from app.services.redis_service import is_redis_available
from app.services.auth import get_or_generate_dashboard_base_path
from app.services.parquet_service import format_bytes
from app.services import backup_service
from app.services.admin_log_service import list_admin_logs, record_admin_action
from app.api.deps import get_current_active_user, get_current_superuser
from app.db.models import User

router = APIRouter(prefix="/system", tags=["System"])

MAX_BACKUP_UPLOAD_BYTES = 512 * 1024 * 1024  # 512 MB safety cap


@router.get("/info")
async def get_system_info(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Get system health and environment status (authenticated dashboard only)."""
    pg_ok = False
    try:
        await db.execute(text("SELECT 1"))
        pg_ok = True
    except Exception:
        pg_ok = False

    # is_clickhouse_available() is a blocking ping — keep it off the event loop.
    ch_ok = await asyncio.to_thread(is_clickhouse_available)
    rd_ok = is_redis_available()
    base_path = await get_or_generate_dashboard_base_path(db)

    return {
        "project": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "dashboard_base_path": base_path,
        "postgres_connected": pg_ok,
        "clickhouse_connected": ch_ok,
        "redis_connected": rd_ok,
        "parquets_dir": os.path.abspath(settings.PARQUETS_DIR),
    }


@router.get("/dashboard-path")
async def get_dashboard_path(db: AsyncSession = Depends(get_db)):
    """
    Return the generated or configured dashboard base path.
    Stays pre-auth: the SPA router needs it to validate the obfuscated URL
    before the user has signed in.
    """
    base_path = await get_or_generate_dashboard_base_path(db)
    return {"dashboard_base_path": base_path}


@router.get("/list-local-parquets")
async def list_local_parquets(
    current_user: User = Depends(get_current_active_user),
):
    """List local Parquet files found in the configured parquets directory (auth required)."""
    files: List[Dict[str, Any]] = []
    dir_path = os.path.abspath(settings.PARQUETS_DIR)

    if os.path.exists(dir_path):
        pattern = os.path.join(dir_path, "**", "*.parquet")
        for f in glob.glob(pattern, recursive=True):
            try:
                sz = os.path.getsize(f)
                mtime = os.path.getmtime(f)
                files.append(
                    {
                        "filename": os.path.basename(f),
                        "path": f,
                        "relative_path": os.path.relpath(f, os.getcwd()),
                        "size_bytes": sz,
                        "size_formatted": format_bytes(sz),
                        "modified_at": datetime.datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M"),
                    }
                )
            except Exception:
                pass

    return {
        "directory": dir_path,
        "count": len(files),
        "files": files,
    }


@router.get("/admin-logs")
async def get_admin_audit_logs(
    response: Response,
    action: Optional[str] = Query(None),
    username: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """
    Paginated admin audit trail: every privileged dashboard action
    (logins, bot settings changes, token lifecycle, dataset mutations...).
    """
    logs, total = await list_admin_logs(
        db,
        limit=limit,
        offset=offset,
        action=action,
        username=username,
    )
    response.headers["X-Total-Count"] = str(total)

    return [
        {
            "id": log.id,
            "user_id": log.user_id,
            "username": log.username,
            "action": log.action,
            "target_type": log.target_type,
            "target_id": log.target_id,
            "detail": log.detail or {},
            "ip_address": log.ip_address,
            "created_at": log.created_at.isoformat() if log.created_at else None,
        }
        for log in logs
    ]


# ==============================================================================
# DATABASE BACKUP / RESTORE (superuser only; automatic delivery OFF by default)
# ==============================================================================

@router.get("/backup/status")
async def get_backup_status(
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """Automatic-backup configuration, last/next run times, and local archives."""
    status = await backup_service.get_backup_status(db)
    status["files"] = backup_service.list_backup_files()[:10]
    return status


@router.put("/backup/settings")
async def update_backup_settings(
    req: Dict[str, Any],
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """
    Configure scheduled backups:
      enabled          (bool, default false)
      interval_hours   (int 1..720, default 24)
      admin_telegram_id (int Telegram user id that receives the archive)
    """
    enabled = bool(req.get("enabled", False))
    interval = req.get("interval_hours", 24)
    admin_raw = req.get("admin_telegram_id")
    try:
        admin_id = int(admin_raw) if admin_raw not in (None, "") else None
    except (TypeError, ValueError):
        raise HTTPException(status_code=400, detail="admin_telegram_id must be a numeric Telegram user ID.")
    if admin_id is not None and admin_id <= 0:
        raise HTTPException(status_code=400, detail="admin_telegram_id must be a positive Telegram user ID.")

    new_settings = await backup_service.save_backup_settings(
        db, enabled=enabled, interval_hours=int(interval), admin_telegram_id=admin_id,
    )
    await record_admin_action(
        db,
        user_id=current_user.id,
        username=current_user.username,
        action="system.backup_settings.update",
        target_type="system",
        target_id="backup",
        detail={"enabled": enabled, "interval_hours": new_settings["interval_hours"], "admin_id": admin_id},
    )
    return new_settings


@router.get("/backup/export")
async def export_backup(
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """Generate a fresh full-database archive and stream it to the admin browser."""
    path, stats = await backup_service.create_backup(db)
    await record_admin_action(
        db,
        user_id=current_user.id,
        username=current_user.username,
        action="system.backup_export",
        target_type="backup",
        target_id=path.name,
        detail={"tables": len(stats), "rows": sum(stats.values())},
    )
    return FileResponse(
        path=str(path),
        media_type="application/gzip",
        filename=path.name,
    )


@router.post("/backup/send")
async def send_backup_to_telegram(
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """Generate a fresh archive and send it right now to the configured admin Telegram ID."""
    backup_settings = await backup_service.get_backup_settings(db)
    admin_id = backup_settings.get("admin_telegram_id")
    if not admin_id:
        raise HTTPException(
            status_code=400,
            detail="No admin Telegram ID configured. Set it in the backup settings first.",
        )

    path, stats = await backup_service.create_backup(db)

    from app.bot.bot_manager import BotManager
    manager = BotManager.get_instance()
    try:
        ok, err = await manager.send_admin_document(
            int(admin_id),
            str(path),
            caption=(
                f"🗄 XRecon Database Backup\n"
                f"Created: {datetime.datetime.utcnow().strftime('%Y-%m-%d %H:%M')} UTC\n"
                f"Tables: {len(stats)} | Rows: {sum(stats.values())}"
            ),
        )
    except RuntimeError as e:
        ok, err = False, str(e)

    await record_admin_action(
        db,
        user_id=current_user.id,
        username=current_user.username,
        action="system.backup_send",
        target_type="backup",
        target_id=path.name,
        detail={"to": admin_id, "sent": ok, "rows": sum(stats.values())},
        status_code=200 if ok else 500,
    )

    return {
        "success": ok,
        "file": path.name,
        "rows": sum(stats.values()),
        "sent_to": admin_id,
        "error": err,
    }


@router.post("/backup/import")
async def import_backup(
    file: UploadFile = File(...),
    confirm: str = Form(""),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db),
):
    """
    Destructive full restore from an uploaded backup archive.
    Requires confirm="REPLACE" — every existing row in every table is replaced.
    """
    if confirm != "REPLACE":
        raise HTTPException(
            status_code=400,
            detail='This action REPLACES the entire database. Send confirm="REPLACE" to proceed.',
        )

    content = await file.read()
    if len(content) > MAX_BACKUP_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Backup file too large.")
    if not file.filename or not file.filename.endswith(".json.gz"):
        raise HTTPException(status_code=400, detail="Expected a xrecon_backup_*.json.gz archive.")

    backup_service.BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    dest = backup_service.BACKUP_DIR / f"xrecon_restore_{stamp}.json.gz"
    with open(dest, "wb") as f:
        f.write(content)

    try:
        counts = await backup_service.restore_backup(db, dest)
    except ValueError as e:
        dest.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=str(e))
    except Exception:
        dest.unlink(missing_ok=True)
        raise

    await record_admin_action(
        db,
        user_id=current_user.id,
        username=current_user.username,
        action="system.backup_import",
        target_type="backup",
        target_id=dest.name,
        detail={"tables": len(counts), "rows": sum(counts.values())},
    )

    return {"success": True, "restored_tables": len(counts), "restored_rows": sum(counts.values()), "counts": counts}

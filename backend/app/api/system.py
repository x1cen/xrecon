import asyncio
import os
import glob
import datetime
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import settings
from app.db.session import get_db
from app.db.clickhouse import is_clickhouse_available
from app.services.redis_service import is_redis_available
from app.services.auth import get_or_generate_dashboard_base_path
from app.services.parquet_service import format_bytes
from app.services.admin_log_service import list_admin_logs
from app.api.deps import get_current_active_user, get_current_superuser
from app.db.models import User

router = APIRouter(prefix="/system", tags=["System"])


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

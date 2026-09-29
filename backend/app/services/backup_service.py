"""
Database backup service for XRecon.

- Export: full logical dump of every PostgreSQL table (state database) into a
  single gzip-compressed JSON archive. ClickHouse search indexes are derived
  from the on-disk parquet files and are intentionally not part of the dump.
- Import: full restore from an archive (destructive — existing rows replaced).
- Scheduled delivery: an asyncio ticker checks whether an automatic backup is
  due and sends the fresh archive to the admin's Telegram ID via the main bot.

Automatic backups are DISABLED by default; the admin opts in from the panel.
"""

import gzip
import json
import logging
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import insert, select, delete, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import Base, AsyncSessionLocal

# Ensure every model is registered on Base.metadata before dump/restore.
import app.db.models  # noqa: F401

logger = logging.getLogger("xrecon.backup")

BACKUP_DIR = Path(__file__).resolve().parent.parent / "backups"
BACKUP_SCHEMA_VERSION = 1
MAX_KEEP_FILES = 20
SCHEDULER_TICK_MINUTES = 15

# SystemSetting keys used for automatic backup configuration.
K_ENABLED = "backup_enabled"
K_INTERVAL = "backup_interval_hours"
K_ADMIN_ID = "backup_admin_telegram_id"
K_LAST_SENT = "backup_last_sent_at"


# ==============================================================================
# Settings (stored in system_settings — no migration needed)
# ==============================================================================

async def get_backup_settings(db: AsyncSession) -> Dict[str, Any]:
    from app.db.models import SystemSetting

    res = await db.execute(select(SystemSetting))
    kv = {s.key: s.value for s in res.scalars().all()}

    def _bool(key: str) -> bool:
        return str(kv.get(key, "false")).strip().lower() == "true"

    def _int(key: str, default: Optional[int] = None) -> Optional[int]:
        try:
            return int(kv[key])
        except (KeyError, TypeError, ValueError):
            return default

    raw_admin = kv.get(K_ADMIN_ID)
    admin_id: Optional[int] = None
    try:
        admin_id = int(raw_admin) if raw_admin not in (None, "") else None
    except (TypeError, ValueError):
        admin_id = None

    return {
        "enabled": _bool(K_ENABLED),
        "interval_hours": _int(K_INTERVAL) or 24,
        "admin_telegram_id": admin_id,
        "last_sent_at": kv.get(K_LAST_SENT) or None,
    }


async def save_backup_settings(
    db: AsyncSession,
    *,
    enabled: bool,
    interval_hours: int,
    admin_telegram_id: Optional[int],
) -> Dict[str, Any]:
    from app.db.models import SystemSetting

    interval_hours = max(1, min(720, int(interval_hours or 24)))
    updates = {
        K_ENABLED: "true" if enabled else "false",
        K_INTERVAL: str(interval_hours),
        K_ADMIN_ID: str(admin_telegram_id) if admin_telegram_id else "",
    }
    for key, value in updates.items():
        res = await db.execute(
            select(SystemSetting).where(SystemSetting.key == key)
        )
        row = res.scalar_one_or_none()
        if row:
            row.value = value
        else:
            db.add(SystemSetting(key=key, value=value))
    await db.commit()
    return await get_backup_settings(db)


def _next_due_at(settings: Dict[str, Any]) -> Optional[datetime]:
    if not settings.get("enabled"):
        return None
    last = settings.get("last_sent_at")
    try:
        last_dt = datetime.fromisoformat(last) if last else None
    except (TypeError, ValueError):
        last_dt = None
    if not last_dt:
        return datetime.utcnow()  # never backed up -> due immediately
    return last_dt + timedelta(hours=int(settings.get("interval_hours") or 24))


async def get_backup_status(db: AsyncSession) -> Dict[str, Any]:
    settings = await get_backup_settings(db)
    due = _next_due_at(settings)
    return {
        **settings,
        "next_due_at": due.isoformat() if due else None,
        "backup_count": len(list_backup_files()),
    }


# ==============================================================================
# Serialization helpers (type-aware, driven by table metadata)
# ==============================================================================

def _serialize_value(col, val):
    if val is None:
        return None
    t = col.type.__class__
    if t.__name__ == "DateTime":
        return val.isoformat() if hasattr(val, "isoformat") else str(val)
    if t.__name__ == "JSON":
        return val
    return val


def _deserialize_value(col, val):
    if val is None:
        return None
    t = col.type.__class__
    name = t.__name__
    if name == "DateTime":
        if isinstance(val, datetime):
            return val
        return datetime.fromisoformat(str(val))
    if name == "JSON":
        return val
    if name == "Boolean":
        if isinstance(val, bool):
            return val
        return str(val).strip().lower() in ("1", "true", "t", "yes")
    if name in ("Integer", "BigInteger", "SmallInteger"):
        return int(val)
    if name in ("Float", "Numeric", "Decimal"):
        return float(val)
    return val


def _row_to_dict(table, row) -> Dict[str, Any]:
    return {
        c.name: _serialize_value(c, getattr(row, c.name))
        for c in table.columns
    }


def _dict_to_row(table, raw: Dict[str, Any]) -> Dict[str, Any]:
    out = {}
    for c in table.columns:
        if c.name in raw:
            out[c.name] = _deserialize_value(c, raw[c.name])
    return out


# ==============================================================================
# Export
# ==============================================================================

async def create_backup(db: AsyncSession) -> Tuple[Path, Dict[str, int]]:
    """Async full dump — one snapshot across all tables in a single session."""
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    path = BACKUP_DIR / f"xrecon_backup_{stamp}.json.gz"

    tables_dump: Dict[str, List[Dict[str, Any]]] = {}
    for table in Base.metadata.sorted_tables:
        res = await db.execute(select(table))
        rows = []
        for row in res.mappings():
            rows.append(
                {c.name: _serialize_value(table.c[c.name], row[c.name]) for c in table.columns}
            )
        tables_dump[table.name] = rows

    payload = {
        "version": BACKUP_SCHEMA_VERSION,
        "created_at": datetime.utcnow().isoformat(),
        "database": "postgresql_state",
        "tables": tables_dump,
    }
    with gzip.open(path, "wt", encoding="utf-8", compresslevel=6) as f:
        json.dump(payload, f, ensure_ascii=False, default=str)

    _prune_old_backups()
    return path, {k: len(v) for k, v in tables_dump.items()}


def list_backup_files() -> List[Dict[str, Any]]:
    if not BACKUP_DIR.exists():
        return []
    files = []
    for p in sorted(BACKUP_DIR.glob("xrecon_backup_*.json.gz"), reverse=True):
        try:
            files.append({
                "filename": p.name,
                "size_bytes": p.stat().st_size,
                "modified_at": datetime.fromtimestamp(p.stat().st_mtime).isoformat(),
            })
        except OSError:
            continue
    return files


def _prune_old_backups() -> None:
    files = sorted(
        BACKUP_DIR.glob("xrecon_backup_*.json.gz"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    for old in files[MAX_KEEP_FILES:]:
        try:
            old.unlink()
        except OSError:
            pass


# ==============================================================================
# Import (destructive full restore)
# ==============================================================================

async def restore_backup(db: AsyncSession, archive_path: Path) -> Dict[str, int]:
    """
    Replace the current database content with the archive content.
    Deletes children before parents, inserts parents before children.
    Runs in one transaction: any failure rolls everything back.
    """
    with gzip.open(archive_path, "rt", encoding="utf-8") as f:
        payload = json.load(f)

    if not isinstance(payload, dict) or "tables" not in payload:
        raise ValueError("Invalid backup archive: missing 'tables' section.")
    if int(payload.get("version", 0)) > BACKUP_SCHEMA_VERSION:
        raise ValueError("Backup archive was created by a newer version of XRecon.")

    backup_tables: Dict[str, List[Dict[str, Any]]] = payload["tables"]
    counts: Dict[str, int] = {}

    sorted_tables = list(Base.metadata.sorted_tables)

    # 1. Delete existing rows — children first.
    for table in reversed(sorted_tables):
        if table.name in backup_tables:
            await db.execute(delete(table))

    # 2. Insert backup rows — parents first, chunked bulk inserts.
    for table in sorted_tables:
        raw_rows = backup_tables.get(table.name) or []
        if not raw_rows:
            counts[table.name] = 0
            continue
        clean_rows = [_dict_to_row(table, r) for r in raw_rows]
        chunk = 500
        for i in range(0, len(clean_rows), chunk):
            await db.execute(insert(table), clean_rows[i:i + chunk])
        counts[table.name] = len(clean_rows)

    # 3. Reset identity sequences (Postgres) so new inserts don't collide
    #    with restored explicit PKs.
    dialect = db.bind.dialect.name if db.bind is not None else ""
    if dialect == "postgresql":
        for table in sorted_tables:
            int_pk = next(
                (c for c in table.columns if c.primary_key and isinstance(c.type.__class__().__class__, object) and c.autoincrement is True), None
            )
            if int_pk is None:
                continue
            try:
                await db.execute(text(
                    f"SELECT setval(pg_get_serial_sequence('{table.name}', '{int_pk.name}'), "
                    f"COALESCE((SELECT MAX({int_pk.name}) FROM {table.name}), 1), "
                    f"COALESCE((SELECT MAX({int_pk.name}) FROM {table.name}) IS NOT NULL, true))"
                ))
            except Exception as e:
                logger.warning(f"Could not reset sequence for {table.name}: {e}")

    await db.commit()
    logger.info(f"Backup restore completed: {counts}")
    return counts


# ==============================================================================
# Scheduled automatic backups (default OFF)
# ==============================================================================

async def run_scheduled_backup_tick() -> Optional[Dict[str, Any]]:
    """
    Called periodically by the lifespan scheduler. When automatic backups are
    enabled and due, generates a fresh archive and delivers it to the admin's
    Telegram ID through the main bot. Returns a small result dict for logging.
    """
    async with AsyncSessionLocal() as db:
        settings = await get_backup_settings(db)

    if not settings.get("enabled"):
        return None

    due = _next_due_at(settings)
    if not due or datetime.utcnow() < due:
        return None

    admin_id = settings.get("admin_telegram_id")
    if not admin_id:
        logger.warning("Automatic backup is due but no admin_telegram_id is configured — skipping.")
        return None

    async with AsyncSessionLocal() as db:
        path, stats = await create_backup(db)

    from app.bot.bot_manager import BotManager
    manager = BotManager.get_instance()
    ok, err = await manager.send_admin_document(
        int(admin_id),
        str(path),
        caption=(
            f"🗄 XRecon Database Backup\n"
            f"Created: {datetime.utcnow().strftime('%Y-%m-%d %H:%M')} UTC\n"
            f"Tables: {len(stats)} | Rows: {sum(stats.values())}"
        ),
    )

    async with AsyncSessionLocal() as db:
        from app.db.models import SystemSetting

        res = await db.execute(select(SystemSetting).where(SystemSetting.key == K_LAST_SENT))
        row = res.scalar_one_or_none()
        now_iso = datetime.utcnow().isoformat()
        if row:
            row.value = now_iso
        else:
            db.add(SystemSetting(key=K_LAST_SENT, value=now_iso))
        await db.commit()

    if ok:
        logger.info(f"Scheduled backup sent to telegram user {admin_id}: {path.name} ({sum(stats.values())} rows)")
    else:
        logger.error(f"Scheduled backup delivery to {admin_id} failed: {err}")

    return {"sent": ok, "file": path.name, "rows": sum(stats.values()), "error": err}

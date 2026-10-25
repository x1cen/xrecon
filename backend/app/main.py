import asyncio
import logging
import os
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.logging_config import setup_logging
from app.db.session import engine, Base, AsyncSessionLocal, init_db
from app.db.models import *  # Import all models for metadata
from app.services.auth import (
    ensure_initial_admin,
    get_or_generate_dashboard_base_path,
)
from app.api.auth import router as auth_router
from app.api.system import router as system_router
from app.api.datasets import router as datasets_router
from app.api.tokens import router as tokens_router
from app.api.search import router as search_router
from app.api.bot import router as bot_router
from app.api.payments import router as payments_router
from app.bot.bot_manager import BotManager

# Configure logging (console + rotating files + structured security log)
setup_logging()
logger = logging.getLogger("xrecon")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Every ClickHouse search query and PyArrow file read is dispatched to the
    # default asyncio executor via `asyncio.to_thread`. Python's default
    # ThreadPoolExecutor caps out at `min(32, cpu_count+4)` workers, which
    # becomes a hard concurrency ceiling under high search traffic — raise it
    # explicitly so many simultaneous ClickHouse queries can run in parallel
    # instead of queueing behind a small worker pool.
    loop = asyncio.get_running_loop()
    loop.set_default_executor(ThreadPoolExecutor(max_workers=64, thread_name_prefix="xrecon-io"))

    # 1. Startup: Initialize database engine & create tables
    logger.info("Initializing database...")
    await init_db()

    # 2. Ensure initial admin user & base path
    async with AsyncSessionLocal() as db:
        admin_user = await ensure_initial_admin(db)
        if admin_user:
            logger.info(
                f"Initial admin verified: username='{admin_user.username}' (must_change_password={admin_user.must_change_password})"
            )

        base_path = await get_or_generate_dashboard_base_path(db)
        app.state.dashboard_base_path = base_path
        logger.info(f"============================================================")
        logger.info(f"  XRECON PLATFORM READY")
        logger.info(f"  Dashboard Base Path: {base_path}")
        display_host = "localhost" if settings.BACKEND_HOST in ("0.0.0.0", "") else settings.BACKEND_HOST
        logger.info(f"  Access Dashboard at: http://{display_host}:{settings.BACKEND_PORT}{base_path}")
        logger.info(f"============================================================")

    # 3. Auto-recovery: Resume any interrupted or pending dataset ingestions
    async def _resume_interrupted_ingestions():
        from app.services.clickhouse_service import run_ingestion_task
        from sqlalchemy import select
        from app.db.models import Dataset
        await asyncio.sleep(1.5)  # brief pause after startup to allow server to bind
        try:
            async with AsyncSessionLocal() as db:
                res = await db.execute(
                    select(Dataset).where(Dataset.status.in_(["indexing", "pending"]))
                )
                interrupted = res.scalars().all()
                if interrupted:
                    logger.info(f"Auto-recovery: Found {len(interrupted)} interrupted/pending dataset(s). Resuming...")
                    for ds in interrupted:
                        logger.info(f" -> Resuming background ingestion for '{ds.dataset_id}' ({ds.display_name})")
                        try:
                            await run_ingestion_task(ds.dataset_id)
                        except Exception as e:
                            logger.error(f"Error resuming ingestion for '{ds.dataset_id}': {e}")
        except Exception as e:
            logger.warning(f"Auto-recovery check skipped or encountered error: {e}")

    asyncio.create_task(_resume_interrupted_ingestions())

    # 4. Telegram Search Bot Startup (if enabled)
    bot_manager = BotManager.get_instance()
    asyncio.create_task(bot_manager.start())

    # 5. Telegram Result Display Bot Startup (if enabled)
    from app.bot.result_bot_manager import ResultBotManager
    result_bot_manager = ResultBotManager.get_instance()
    asyncio.create_task(result_bot_manager.start())

    # 6. Scheduled database backups (disabled by default; the admin opts in
    #    from the dashboard). The ticker only acts when backup_enabled=true.
    async def _backup_scheduler():
        from app.services.backup_service import run_scheduled_backup_tick, SCHEDULER_TICK_MINUTES

        logger.info("Backup scheduler started (automatic backups are OFF until enabled).")
        while True:
            await asyncio.sleep(SCHEDULER_TICK_MINUTES * 60)
            try:
                result = await run_scheduled_backup_tick()
                if result:
                    logger.info(f"Scheduled backup tick: {result}")
            except Exception as e:
                logger.error(f"Scheduled backup failed: {e}")

    backup_scheduler_task = asyncio.create_task(_backup_scheduler())

    yield

    # Shutdown
    backup_scheduler_task.cancel()
    await result_bot_manager.stop()
    await bot_manager.stop()
    await engine.dispose()
    logger.info("Database connections closed.")


# Swagger/OpenAPI exposure is switchable for public deployments
# (DOCS_ENABLED=false removes /docs, /redoc and /openapi.json).
_docs_url = f"{settings.API_V1_STR}/docs" if settings.DOCS_ENABLED else None
_redoc_url = f"{settings.API_V1_STR}/redoc" if settings.DOCS_ENABLED else None
_openapi_url = f"{settings.API_V1_STR}/openapi.json" if settings.DOCS_ENABLED else None

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="High-performance Parquet Indexer & ClickHouse Search Engine with FastAPI",
    lifespan=lifespan,
    docs_url=_docs_url,
    redoc_url=_redoc_url,
    openapi_url=_openapi_url,
)

# GZip large JSON search result payloads (result sets can be hundreds of rows)
# and static assets — cheap CPU cost, meaningfully lower bandwidth/latency
# under load, especially over slower client connections.
app.add_middleware(GZipMiddleware, minimum_size=1024)


# Security headers on every response (clickjacking, MIME sniffing, referrer leak)
@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault(
        "Content-Security-Policy",
        "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data: blob:; font-src 'self' data:; connect-src 'self'; "
        "frame-ancestors 'none'; base-uri 'self'",
    )
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    return response


# CORS Middleware — explicit origin allow-list (never wildcard + credentials)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=[
        "X-RateLimit-Limit-Hour",
        "X-RateLimit-Remaining-Hour",
        "X-RateLimit-Limit-Day",
        "X-RateLimit-Remaining-Day",
        "X-RateLimit-Limit-Week",
        "X-RateLimit-Remaining-Week",
        "X-Total-Count",
        "Retry-After",
    ],
)

# Include API Routers
app.include_router(auth_router, prefix=settings.API_V1_STR)
app.include_router(system_router, prefix=settings.API_V1_STR)
app.include_router(datasets_router, prefix=settings.API_V1_STR)
app.include_router(tokens_router, prefix=settings.API_V1_STR)
app.include_router(search_router, prefix=settings.API_V1_STR)
app.include_router(bot_router, prefix=settings.API_V1_STR)
app.include_router(payments_router, prefix=settings.API_V1_STR)


# Root redirect to active dashboard base path
@app.get("/")
async def root():
    """Auto-redirect root access to the active dashboard base path."""
    base_path = getattr(app.state, "dashboard_base_path", "dash_xrecon").strip("/")
    return RedirectResponse(url=f"/{base_path}/datasets")


# Locate frontend dist directory across docker and local filesystem
_candidate_dist_dirs = [
    "/frontend/dist",
    os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "dist")),
    "/app/frontend/dist",
]
dist_dir = next((d for d in _candidate_dist_dirs if os.path.exists(d)), _candidate_dist_dirs[0])
assets_dir = os.path.join(dist_dir, "assets")

if os.path.exists(assets_dir):
    app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")
if os.path.exists(dist_dir):
    app.mount("/static", StaticFiles(directory=dist_dir), name="static")


@app.get("/{full_path:path}")
async def serve_dashboard(full_path: str):
    """
    Serve dashboard on port 8000.
    Handles asset redirects, authorized base path, and SPA fallback.
    """
    base_path = getattr(app.state, "dashboard_base_path", "dash_xrecon").strip("/")
    clean_req = full_path.strip("/")

    # If an asset was requested under /{base_path}/assets/..., redirect to /assets/...
    if clean_req.startswith(f"{base_path}/assets/"):
        asset_name = clean_req[len(f"{base_path}/assets/"):]
        return RedirectResponse(url=f"/assets/{asset_name}")

    if clean_req.startswith("assets/"):
        asset_name = clean_req[len("assets/"):]
        return RedirectResponse(url=f"/assets/{asset_name}")

    if base_path and (clean_req == base_path or clean_req.startswith(f"{base_path}/")):
        index_file = os.path.join(dist_dir, "index.html")
        if os.path.exists(index_file):
            from fastapi.responses import FileResponse
            return FileResponse(index_file)

    # Any other route redirects to the authorized dashboard base path
    return RedirectResponse(url=f"/{base_path}/datasets")

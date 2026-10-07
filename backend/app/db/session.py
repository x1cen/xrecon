import logging
from typing import AsyncGenerator
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import declarative_base
from app.config import settings

logger = logging.getLogger("xrecon.db")

Base = declarative_base()

# Determine database URL
primary_url = settings.get_database_url()


def _build_engine(url: str):
    """
    Create the async engine with a connection pool sized for concurrent API
    traffic. SQLite (used only as a local dev fallback) doesn't support these
    pool-sizing kwargs, so they're applied only for real database backends
    (Postgres) where many simultaneous requests genuinely need distinct
    connections instead of serializing on a single one.
    """
    if url.startswith("sqlite"):
        return create_async_engine(url, echo=False, future=True)
    return create_async_engine(
        url,
        echo=False,
        future=True,
        pool_pre_ping=True,
        pool_size=20,          # baseline concurrent connections kept warm
        max_overflow=30,       # burst capacity above pool_size under load spikes
        pool_recycle=1800,     # recycle connections every 30 min to avoid stale/dead sockets
        pool_timeout=30,       # fail fast instead of hanging indefinitely for a free connection
    )


engine = _build_engine(primary_url)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


async def init_db():
    """
    Verify the primary database connection. By default the app fails fast when
    Postgres is unreachable (no silent SQLite fallback in production paths) —
    set ALLOW_SQLITE_FALLBACK=true for throwaway local dev without docker.
    """
    global engine, AsyncSessionLocal
    try:
        async with engine.begin() as conn:
            await conn.execute(text("SELECT 1"))
        logger.info(f"Connected to primary database: {primary_url.split('@')[-1] if '@' in primary_url else primary_url}")
    except Exception as e:
        if not settings.ALLOW_SQLITE_FALLBACK:
            logger.error(
                f"Cannot connect to primary database ({e}). "
                "Refusing to start (set ALLOW_SQLITE_FALLBACK=true to permit the "
                "local sqlite dev fallback)."
            )
            raise
        logger.warning(
            f"Cannot connect to primary PostgreSQL database ({e}). "
            f"Falling back to local SQLite engine (sqlite+aiosqlite:///./xrecon.db) for development."
        )
        sqlite_url = "sqlite+aiosqlite:///./xrecon.db"
        engine = _build_engine(sqlite_url)
        AsyncSessionLocal.configure(bind=engine)

    # Initialize tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

        # Migration check: inspect existing columns on datasets table
        cols = set()
        try:
            res = await conn.execute(
                text(
                    "SELECT column_name FROM information_schema.columns WHERE table_name = 'datasets'"
                )
            )
            cols = {row[0].lower() for row in res.fetchall()}
        except Exception:
            pass

        if not cols:
            try:
                res = await conn.execute(text("PRAGMA table_info(datasets)"))
                cols = {row[1].lower() for row in res.fetchall()}
            except Exception:
                pass

        migrations = [
            ("file_hash", "VARCHAR(64)"),
            ("description", "TEXT"),
            ("order_by_columns", "JSON"),
            ("order_by_direction", "VARCHAR(10) DEFAULT 'asc'"),
            ("display_columns", "JSON"),
        ]

        for col_name, col_type in migrations:
            if col_name.lower() not in cols:
                try:
                    await conn.execute(
                        text(f"ALTER TABLE datasets ADD COLUMN {col_name} {col_type}")
                    )
                    logger.info(f"Added column {col_name} to datasets table")
                except Exception as e:
                    logger.warning(f"Could not add column {col_name}: {e}")

        # Ensure default values for existing rows
        try:
            await conn.execute(
                text("UPDATE datasets SET order_by_columns = '[]' WHERE order_by_columns IS NULL")
            )
            await conn.execute(
                text("UPDATE datasets SET display_columns = '[]' WHERE display_columns IS NULL")
            )
            await conn.execute(
                text("UPDATE datasets SET order_by_direction = 'asc' WHERE order_by_direction IS NULL")
            )
        except Exception:
            pass

        # Migration check for api_tokens table (api_key column)
        token_cols = set()
        try:
            res = await conn.execute(
                text(
                    "SELECT column_name FROM information_schema.columns WHERE table_name = 'api_tokens'"
                )
            )
            token_cols = {row[0].lower() for row in res.fetchall()}
        except Exception:
            pass

        if not token_cols:
            try:
                res = await conn.execute(text("PRAGMA table_info(api_tokens)"))
                token_cols = {row[1].lower() for row in res.fetchall()}
            except Exception:
                pass

        if "api_key" not in token_cols:
            try:
                await conn.execute(text("ALTER TABLE api_tokens ADD COLUMN api_key VARCHAR(255)"))
                logger.info("Added column api_key to api_tokens table")
            except Exception as e:
                logger.warning(f"Could not add api_key to api_tokens: {e}")

        # Security hardening: raw API keys are no longer stored. Wipe any
        # plaintext keys persisted by older versions (hash column is authoritative).
        try:
            await conn.execute(text("UPDATE api_tokens SET api_key = NULL WHERE api_key IS NOT NULL"))
        except Exception:
            pass

        # Migration: users.token_version (JWT revocation on password change)
        try:
            user_cols = set()
            try:
                res = await conn.execute(
                    text("SELECT column_name FROM information_schema.columns WHERE table_name = 'users'")
                )
                user_cols = {row[0].lower() for row in res.fetchall()}
            except Exception:
                pass
            if not user_cols:
                try:
                    res = await conn.execute(text("PRAGMA table_info(users)"))
                    user_cols = {row[1].lower() for row in res.fetchall()}
                except Exception:
                    pass
            if "token_version" not in user_cols and user_cols:
                await conn.execute(text("ALTER TABLE users ADD COLUMN token_version INTEGER DEFAULT 0 NOT NULL"))
                logger.info("Added column token_version to users table")
        except Exception as e:
            logger.warning(f"Could not add token_version to users: {e}")

        # Security: one redemption per (code, user) — enforced at DB level so
        # concurrent bot handlers cannot double-redeem.
        try:
            await conn.execute(
                text(
                    "CREATE UNIQUE INDEX IF NOT EXISTS uq_gift_redemption_code_user "
                    "ON gift_code_redemptions (code_id, user_id)"
                )
            )
        except Exception as e:
            logger.warning(f"Could not create unique index on gift_code_redemptions: {e}")

        # Ensure bot_settings row exists and has all new columns
        try:
            bot_cols = set()
            try:
                res = await conn.execute(
                    text("SELECT column_name FROM information_schema.columns WHERE table_name = 'bot_settings'")
                )
                bot_cols = {row[0].lower() for row in res.fetchall()}
            except Exception:
                pass

            if not bot_cols:
                try:
                    res = await conn.execute(text("PRAGMA table_info(bot_settings)"))
                    bot_cols = {row[1].lower() for row in res.fetchall()}
                except Exception:
                    pass

            bot_migrations = [
                ("dataset_display_fields", "JSON DEFAULT '{}'"),
                ("dataset_field_aliases", "JSON DEFAULT '{}'"),
                ("initial_user_coins", "INTEGER DEFAULT 100"),
                ("referral_reward_coins", "INTEGER DEFAULT 10"),
                ("default_field_cost", "INTEGER DEFAULT 5"),
                ("dataset_field_costs", "JSON DEFAULT '{}'"),
                ("forced_join_enabled", "BOOLEAN DEFAULT FALSE"),
                ("forced_join_bot_token", "VARCHAR(255) DEFAULT ''"),
                ("forced_join_api_endpoint", "VARCHAR(255) DEFAULT 'https://api.telegram.org'"),
                ("forced_join_channels", "JSON DEFAULT '[]'"),
                ("result_bot_enabled", "BOOLEAN DEFAULT FALSE"),
                ("result_bot_token", "VARCHAR(255) DEFAULT ''"),
                ("result_bot_username", "VARCHAR(255) DEFAULT ''"),
                ("result_bot_api_endpoint", "VARCHAR(255) DEFAULT 'https://api.telegram.org'"),
            ]
            for col_name, col_type in bot_migrations:
                if col_name.lower() not in bot_cols:
                    try:
                        await conn.execute(text(f"ALTER TABLE bot_settings ADD COLUMN {col_name} {col_type}"))
                        logger.info(f"Added column {col_name} to bot_settings")
                    except Exception as e:
                        logger.warning(f"Could not add {col_name} to bot_settings: {e}")

            res = await conn.execute(text("SELECT id FROM bot_settings WHERE id = 1"))
            if not res.scalar_one_or_none():
                # Every NOT NULL column must be provided — on a fresh Postgres
                # database a failed INSERT aborts the whole migration transaction.
                await conn.execute(
                    text(
                        "INSERT INTO bot_settings (id, is_enabled, bot_token, allowed_datasets, dataset_fields, initial_user_coins, referral_reward_coins, default_field_cost, dataset_field_costs, forced_join_enabled, forced_join_bot_token, forced_join_api_endpoint, forced_join_channels, result_bot_enabled, result_bot_token, result_bot_username, result_bot_api_endpoint, created_at, updated_at) "
                        "VALUES (1, false, '', '[]', '{}', 100, 10, 5, '{}', false, '', 'https://api.telegram.org', '[]', false, '', '', 'https://api.telegram.org', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
                    )
                )
                logger.info("Initialized default bot_settings record (id=1)")
        except Exception as e:
            logger.warning(f"Could not initialize bot_settings row: {e}")

        # Ensure payment_settings singleton row exists (OxaPay gateway config)
        try:
            res = await conn.execute(text("SELECT id FROM payment_settings WHERE id = 1"))
            if not res.scalar_one_or_none():
                await conn.execute(
                    text(
                        "INSERT INTO payment_settings (id, is_enabled, merchant_api_key, sandbox, currency, callback_base_url, return_url, created_at, updated_at) "
                        "VALUES (1, false, '', false, 'USD', '', '', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
                    )
                )
                logger.info("Initialized default payment_settings record (id=1)")
        except Exception as e:
            logger.warning(f"Could not initialize payment_settings row: {e}")

        # Migration: add is_banned, banned_until, is_exempt_from_forced_join, allowed_datasets to bot_users if missing
        try:
            bu_cols = set()
            try:
                res = await conn.execute(
                    text("SELECT column_name FROM information_schema.columns WHERE table_name = 'bot_users'")
                )
                bu_cols = {row[0].lower() for row in res.fetchall()}
            except Exception:
                pass
            if not bu_cols:
                try:
                    res = await conn.execute(text("PRAGMA table_info(bot_users)"))
                    bu_cols = {row[1].lower() for row in res.fetchall()}
                except Exception:
                    pass

            bot_user_migrations = [
                ("is_banned", "BOOLEAN DEFAULT FALSE"),
                ("banned_until", "TIMESTAMP NULL"),
                ("is_exempt_from_forced_join", "BOOLEAN DEFAULT FALSE"),
                ("allowed_datasets", "JSON NULL"),
            ]
            for col_name, col_type in bot_user_migrations:
                if col_name.lower() not in bu_cols and bu_cols:
                    try:
                        await conn.execute(text(f"ALTER TABLE bot_users ADD COLUMN {col_name} {col_type}"))
                        logger.info(f"Added column {col_name} to bot_users")
                    except Exception as e:
                        logger.warning(f"Could not add {col_name} to bot_users: {e}")
        except Exception as e:
            logger.warning(f"bot_users migration error: {e}")


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()

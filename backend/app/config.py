import os
import secrets
from pathlib import Path
from typing import List, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict

# Known insecure default keys that must never be used to sign tokens.
_INSECURE_SECRET_DEFAULTS = {
    "",
    "xrecon_super_secret_jwt_key_change_in_production_9f82d1c",
    "xrecon_super_secret_jwt_key_change_in_production_9f82d1c ",
    "change_me",
    "secret",
    "secret_key",
}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )

    # Project Info
    PROJECT_NAME: str = "XRecon"
    VERSION: str = "0.1.0"
    API_V1_STR: str = "/api/v1"

    # Service Hosts & Ports
    BACKEND_HOST: str = "0.0.0.0"
    BACKEND_PORT: int = 8000
    SERVER_HOST: Optional[str] = None
    FRONTEND_HOST: Optional[str] = None
    FRONTEND_PORT: int = 5173

    # Security & Auth
    # Leave SECRET_KEY empty to auto-generate a persistent random secret on
    # first startup (stored next to the backend package in `.secret_key`).
    # Always set an explicit value in production (e.g. docker compose env).
    SECRET_KEY: str = ""
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # Swagger UI / OpenAPI schema exposure (disable on public deployments)
    DOCS_ENABLED: bool = True

    # Dashboard Base Path (e.g., /admin_panel or empty to auto-generate)
    DASHBOARD_BASE_PATH: str = ""

    # Publicly reachable base URL for the backend API (used in sample cURL commands
    # and search endpoint examples shown to API token holders). This must be the
    # externally accessible address (e.g. http://localhost:8000 or https://api.example.com),
    # NOT the internal Docker service hostname, since it's consumed by external clients.
    PUBLIC_API_BASE_URL: str = ""

    # Initial Admin Credentials (set in .env, forced password change on first login)
    INITIAL_ADMIN_USERNAME: str = "admin"
    INITIAL_ADMIN_PASSWORD: str = "admin123456"

    # PostgreSQL Configuration
    POSTGRES_SERVER: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgres"
    POSTGRES_DB: str = "xrecon"
    DATABASE_URL: Optional[str] = None

    # ClickHouse Configuration
    CLICKHOUSE_HOST: str = "localhost"
    CLICKHOUSE_PORT: int = 8123  # HTTP Interface
    CLICKHOUSE_NATIVE_PORT: int = 9000
    CLICKHOUSE_USER: str = "default"
    CLICKHOUSE_PASSWORD: str = ""
    CLICKHOUSE_DB: str = "xrecon"

    # Redis (caching, rate limit counters, search query logs)
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0

    # Local storage & Parquets
    PARQUETS_DIR: str = "./parquets"

    # Security: allow-list of hosts the admin-configurable Telegram Bot API
    # endpoints may talk to (SSRF guard). Comma separated in .env.
    TELEGRAM_API_ALLOWED_HOSTS: str = "api.telegram.org,api.telegram.org."

    # CORS: explicit origin allow-list (no wildcard with credentials).
    # The SPA is served same-origin in production, so these only matter for
    # local Vite dev servers and separately hosted frontends.
    CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
        "https://dash.beshkan.space",
        "http://dash.beshkan.space",
    ]

    # Login throttling (per IP): max failed attempts inside the window before lockout
    LOGIN_MAX_ATTEMPTS: int = 10
    LOGIN_WINDOW_SECONDS: int = 300
    LOGIN_LOCKOUT_SECONDS: int = 900

    # Filesystem access for dataset ingestion is confined to PARQUETS_DIR unless
    # explicitly relaxed for exotic local setups.
    RESTRICT_PARQUETS_TO_DIR: bool = True

    # When Postgres is unreachable at startup, fail fast by default. Set true
    # only for throwaway local dev without docker (uses ./xrecon.db).
    ALLOW_SQLITE_FALLBACK: bool = False

    def get_database_url(self) -> str:
        if self.DATABASE_URL:
            return self.DATABASE_URL
        return f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_SERVER}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"

    def telegram_allowed_hosts(self) -> List[str]:
        raw = (self.TELEGRAM_API_ALLOWED_HOSTS or "").strip()
        if not raw:
            return ["api.telegram.org"]
        hosts = [h.strip().lower().rstrip(".") for h in raw.split(",") if h.strip()]
        return hosts or ["api.telegram.org"]


def _resolve_secret_key(secret_key: str) -> str:
    """
    Guarantee a non-default, non-empty signing secret.

    If SECRET_KEY is unset (or a known insecure default), a 64-byte random
    secret is generated once and persisted beside the backend package so
    restarts keep validating existing tokens. Explicit env values always win.
    """
    if secret_key and secret_key.strip() not in _INSECURE_SECRET_DEFAULTS:
        return secret_key.strip()

    key_file = Path(__file__).resolve().parent.parent / ".secret_key"
    try:
        if key_file.exists():
            stored = key_file.read_text(encoding="utf-8").strip()
            if stored:
                return stored
        generated = secrets.token_hex(64)
        key_file.write_text(generated, encoding="utf-8")
        try:
            os.chmod(key_file, 0o600)
        except OSError:
            pass
        print(
            "[XRECON][SECURITY] SECRET_KEY was not configured — generated a random key "
            f"and stored it in {key_file}. Set SECRET_KEY in .env for production clusters "
            "with more than one instance."
        )
        return generated
    except OSError:
        # Read-only filesystem (rare): fall back to an ephemeral random key.
        print(
            "[XRECON][SECURITY] SECRET_KEY not configured and .secret_key is not writable; "
            "using an ephemeral random key (all sessions invalidate on restart)."
        )
        return secrets.token_hex(64)


settings = Settings()
settings.SECRET_KEY = _resolve_secret_key(settings.SECRET_KEY)

import secrets
import uuid as uuid_lib
from datetime import datetime, timedelta
from typing import Optional, Tuple
import bcrypt
import jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import settings
from app.db.models import User, SystemSetting


def hash_password(password: str) -> str:
    """Hash password using bcrypt."""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password against bcrypt hash."""
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"), hashed_password.encode("utf-8")
        )
    except Exception:
        return False


def create_access_token(
    data: dict, expires_delta: Optional[timedelta] = None, token_version: int = 0
) -> str:
    """
    Generate JWT access token.

    Embeds `ver` (the user's token_version) and a unique `jti` so individual
    sessions can be revoked by bumping token_version (password change /
    compromise response) — old tokens are rejected on next use.
    """
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )
    to_encode.update({"exp": expire, "jti": uuid_lib.uuid4().hex, "ver": token_version})
    encoded_jwt = jwt.encode(
        to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM
    )
    return encoded_jwt


def decode_access_token(token: str) -> Optional[dict]:
    """Decode and validate JWT access token."""
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
        return payload
    except jwt.PyJWTError:
        return None


async def ensure_initial_admin(db: AsyncSession) -> User:
    """Ensure the initial admin user exists in DB based on .env config."""
    result = await db.execute(
        select(User).where(User.username == settings.INITIAL_ADMIN_USERNAME)
    )
    user = result.scalar_one_or_none()
    if not user:
        # Check if ANY user exists
        any_user = (await db.execute(select(User))).first()
        if not any_user:
            # First time bootstrap: create initial admin with must_change_password=True
            user = User(
                username=settings.INITIAL_ADMIN_USERNAME,
                hashed_password=hash_password(settings.INITIAL_ADMIN_PASSWORD),
                is_active=True,
                is_superuser=True,
                must_change_password=True,
            )
            db.add(user)
            await db.commit()
            await db.refresh(user)
    return user


async def get_or_generate_dashboard_base_path(db: AsyncSession) -> str:
    """
    Get configured or auto-generated dashboard base path.
    Stored in system_settings if not explicitly provided in .env.
    """
    if settings.DASHBOARD_BASE_PATH and settings.DASHBOARD_BASE_PATH.strip():
        path = settings.DASHBOARD_BASE_PATH.strip()
        if not path.startswith("/"):
            path = "/" + path
        return path

    # Check DB
    result = await db.execute(
        select(SystemSetting).where(SystemSetting.key == "dashboard_base_path")
    )
    setting = result.scalar_one_or_none()
    if setting and setting.value:
        return setting.value

    # Auto-generate a random secure base path: e.g. /dash_a7f92b
    generated_path = f"/dash_{secrets.token_hex(4)}"
    new_setting = SystemSetting(key="dashboard_base_path", value=generated_path)
    db.add(new_setting)
    await db.commit()
    return generated_path

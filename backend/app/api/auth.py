from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import settings
from app.db.session import get_db
from app.db.models import User
from app.schemas.auth import (
    LoginRequest,
    ChangePasswordRequest,
    Token,
    UserResponse,
)
from app.services.auth import (
    verify_password,
    hash_password,
    create_access_token,
)
from app.services.redis_service import (
    check_login_throttle,
    record_login_failure,
    reset_login_failures,
)
from app.services.admin_log_service import record_admin_action
from app.logging_config import log_security_event
from app.api.deps import get_current_user

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _client_ip(request: Request) -> str:
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


@router.post("/login", response_model=Token)
async def login(req: LoginRequest, request: Request, db: AsyncSession = Depends(get_db)):
    """Authenticate user and return JWT token (brute-force throttled per IP)."""
    ip = _client_ip(request)
    throttle_id = f"ip:{ip}"

    allowed, retry_after = check_login_throttle(
        throttle_id,
        max_attempts=settings.LOGIN_MAX_ATTEMPTS,
        window_sec=settings.LOGIN_WINDOW_SECONDS,
        lockout_sec=settings.LOGIN_LOCKOUT_SECONDS,
    )
    if not allowed:
        log_security_event("login_locked_out", ip=ip, username=req.username)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "error": "TOO_MANY_ATTEMPTS",
                "message": f"Too many failed login attempts. Try again in {max(retry_after, 1)} seconds.",
                "retry_after_seconds": max(retry_after, 1),
            },
            headers={"Retry-After": str(max(retry_after, 1))},
        )

    result = await db.execute(select(User).where(User.username == req.username))
    user = result.scalar_one_or_none()

    if not user or not verify_password(req.password, user.hashed_password):
        record_login_failure(throttle_id, settings.LOGIN_WINDOW_SECONDS)
        log_security_event("login_failed", ip=ip, username=req.username)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
        )

    if not user.is_active:
        log_security_event("login_inactive_user", ip=ip, username=user.username)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User account is inactive",
        )

    reset_login_failures(throttle_id)

    # Force rotation of the well-known bootstrap password on first use.
    if user.must_change_password is False and verify_password(
        settings.INITIAL_ADMIN_PASSWORD, user.hashed_password
    ):
        user.must_change_password = True
        await db.commit()
        await db.refresh(user)
        log_security_event(
            "default_password_detected",
            level=30,
            ip=ip,
            username=user.username,
        )

    access_token = create_access_token(
        data={"sub": user.username, "must_change_password": user.must_change_password},
        token_version=user.token_version or 0,
    )

    await record_admin_action(
        db,
        user_id=user.id,
        username=user.username,
        action="auth.login",
        target_type="user",
        target_id=user.id,
        ip_address=ip,
        status_code=200,
    )

    return Token(
        access_token=access_token,
        token_type="bearer",
        must_change_password=user.must_change_password,
        user=UserResponse.model_validate(user),
    )


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    """Get current authenticated user info."""
    return UserResponse.model_validate(current_user)


@router.post("/change-password", response_model=Token)
async def change_password(
    req: ChangePasswordRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Change user password. If user had must_change_password=True,
    this updates it to False and issues a fresh token. All previously
    issued sessions are revoked via the token_version bump.
    """
    if req.new_password != req.confirm_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password and confirmation do not match",
        )

    if not verify_password(req.current_password, current_user.hashed_password):
        log_security_event(
            "password_change_failed", ip=_client_ip(request), username=current_user.username
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )

    current_user.hashed_password = hash_password(req.new_password)
    current_user.must_change_password = False
    current_user.token_version = (current_user.token_version or 0) + 1
    await db.commit()
    await db.refresh(current_user)

    # Issue new token with updated status + version
    new_token = create_access_token(
        data={"sub": current_user.username, "must_change_password": False},
        token_version=current_user.token_version,
    )

    await record_admin_action(
        db,
        user_id=current_user.id,
        username=current_user.username,
        action="auth.change_password",
        target_type="user",
        target_id=current_user.id,
        ip_address=_client_ip(request),
        status_code=200,
    )

    return Token(
        access_token=new_token,
        token_type="bearer",
        must_change_password=False,
        user=UserResponse.model_validate(current_user),
    )

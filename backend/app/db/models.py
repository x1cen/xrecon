import datetime
from sqlalchemy import (
    Column,
    Integer,
    BigInteger,
    String,
    Boolean,
    DateTime,
    Text,
    JSON,
    Float,
    ForeignKey,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from app.db.session import Base


class SystemSetting(Base):
    __tablename__ = "system_settings"

    key = Column(String(100), primary_key=True)
    value = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(
        DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow
    )


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    is_superuser = Column(Boolean, default=True)
    must_change_password = Column(Boolean, default=True, nullable=False)
    # Incremented on password change / explicit revocation; JWTs embed the
    # version they were issued with and older ones are rejected on use.
    token_version = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(
        DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow
    )


class Dataset(Base):
    __tablename__ = "datasets"

    id = Column(Integer, primary_key=True, index=True)
    dataset_id = Column(String(100), unique=True, index=True, nullable=False)
    display_name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)  # Optional notes/description
    file_path = Column(String(1024), nullable=False)
    file_hash = Column(String(64), index=True, nullable=True)  # SHA-256 hash for deduplication
    clickhouse_table = Column(String(100), nullable=False)
    total_rows = Column(BigInteger, default=0)
    file_size_bytes = Column(BigInteger, default=0)
    schema_info = Column(JSON, default=list)  # [{'name': 'col', 'type': 'String', ...}]
    indexed_columns = Column(JSON, default=list)  # ['col1', 'col2']
    order_by_columns = Column(JSON, default=list)  # Columns to order by, e.g. ['phone_number']
    order_by_direction = Column(String(10), default="asc")  # 'asc' or 'desc'
    display_columns = Column(JSON, default=list)  # Columns to display in output; empty means all
    status = Column(String(50), default="pending")  # pending, indexing, ready, failed
    indexed_rows = Column(BigInteger, default=0)
    progress_percent = Column(Float, default=0.0)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(
        DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow
    )
    indexed_at = Column(DateTime, nullable=True)


class ApiToken(Base):
    __tablename__ = "api_tokens"

    id = Column(Integer, primary_key=True, index=True)
    token_uuid = Column(String(64), unique=True, index=True, nullable=False)
    api_key_hash = Column(String(255), nullable=False)
    api_key_prefix = Column(String(32), nullable=False)
    # Deprecated: raw keys are never persisted; only the SHA-256 hash + prefix.
    # Kept as a nullable column for schema compatibility with older deployments.
    api_key = Column(String(255), nullable=True)
    name = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    allowed_datasets = Column(JSON, nullable=True)  # list of dataset_ids or None for all
    rate_limit_hourly = Column(Integer, nullable=True, default=0)  # 0 or None = unlimited
    rate_limit_daily = Column(Integer, nullable=True, default=0)
    rate_limit_weekly = Column(Integer, nullable=True, default=0)
    expires_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    last_used_at = Column(DateTime, nullable=True)
    total_requests = Column(BigInteger, default=0)

    usage_logs = relationship(
        "TokenUsageLog", back_populates="token", cascade="all, delete-orphan"
    )


class TokenUsageLog(Base):
    __tablename__ = "token_usage_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    token_id = Column(
        Integer, ForeignKey("api_tokens.id", ondelete="CASCADE"), index=True
    )
    timestamp = Column(DateTime, default=datetime.datetime.utcnow, index=True)
    dataset_id = Column(String(100), nullable=True)
    field = Column(String(100), nullable=True)
    status_code = Column(Integer, default=200)
    latency_ms = Column(Float, default=0.0)
    ip_address = Column(String(64), nullable=True)

    token = relationship("ApiToken", back_populates="usage_logs")


class BotSettings(Base):
    __tablename__ = "bot_settings"

    id = Column(Integer, primary_key=True, default=1)
    is_enabled = Column(Boolean, default=False, nullable=False)
    bot_token = Column(String(255), nullable=True, default="")
    api_id = Column(Integer, nullable=True)
    api_hash = Column(String(255), nullable=True, default="")
    allowed_datasets = Column(JSON, nullable=True, default=list)  # list of dataset_ids
    dataset_fields = Column(JSON, nullable=True, default=dict)    # {dataset_id: [searchable_col1, col2]}
    dataset_display_fields = Column(JSON, nullable=True, default=dict)  # {dataset_id: [display_col1, col2]}
    dataset_field_aliases = Column(JSON, nullable=True, default=dict)  # {dataset_id: {col: "Display Alias"}}
    welcome_message_fa = Column(Text, nullable=True)
    welcome_message_en = Column(Text, nullable=True)

    # Wallet & Coin Economy
    initial_user_coins = Column(Integer, default=100, nullable=False)
    referral_reward_coins = Column(Integer, default=10, nullable=False)
    default_field_cost = Column(Integer, default=5, nullable=False)
    dataset_field_costs = Column(JSON, nullable=True, default=dict)  # {dataset_id: {field_name: cost_int}}
    search_cache_max_records = Column(Integer, default=15, nullable=False)
    search_cache_ttl_minutes = Column(Integer, default=10, nullable=False)

    # Forced Join via Official Telegram Bot API (HTTP)
    forced_join_enabled = Column(Boolean, default=False, nullable=False)
    forced_join_bot_token = Column(String(255), nullable=True, default="")
    forced_join_api_endpoint = Column(String(255), nullable=True, default="https://api.telegram.org")
    forced_join_channels = Column(JSON, nullable=True, default=list)  # list of {"chat_id": ..., "title": ..., "username": ..., "invite_link": ...}

    # Protected Result Display Bot (official Bot API, protect_content=True)
    result_bot_enabled = Column(Boolean, default=False, nullable=False)
    result_bot_token = Column(String(255), nullable=True, default="")
    result_bot_username = Column(String(255), nullable=True, default="")
    result_bot_api_endpoint = Column(String(255), nullable=True, default="https://api.telegram.org")

    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)


class BotUser(Base):
    __tablename__ = "bot_users"

    user_id = Column(BigInteger, primary_key=True, autoincrement=False)
    first_name = Column(String(255), nullable=True, default="")
    username = Column(String(255), nullable=True)
    coins = Column(Integer, default=100, nullable=False)
    total_spent_coins = Column(Integer, default=0, nullable=False)
    invited_by = Column(BigInteger, nullable=True, index=True)
    referral_count = Column(Integer, default=0, nullable=False)
    lang = Column(String(10), default="fa", nullable=False)
    has_started = Column(Boolean, default=False, nullable=False)
    is_banned = Column(Boolean, default=False, nullable=False)
    banned_until = Column(DateTime, nullable=True)
    is_exempt_from_forced_join = Column(Boolean, default=False, nullable=False)
    allowed_datasets = Column(JSON, nullable=True)  # None = default (all bot allowed datasets); list of str
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    last_active_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)


class BotReferral(Base):
    __tablename__ = "bot_referrals"

    id = Column(Integer, primary_key=True, autoincrement=True)
    inviter_id = Column(BigInteger, nullable=False, index=True)
    invited_user_id = Column(BigInteger, nullable=False, index=True)
    reward_coins = Column(Integer, default=10, nullable=False)
    status = Column(String(20), default="pending", nullable=False)  # "pending", "completed"
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)


class GiftCode(Base):
    __tablename__ = "gift_codes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(100), unique=True, index=True, nullable=False)
    coins = Column(Integer, default=10, nullable=False)
    max_uses = Column(Integer, nullable=True)        # None = unlimited
    used_count = Column(Integer, default=0, nullable=False)
    expires_at = Column(DateTime, nullable=True)     # None = no expiry
    allowed_user_ids = Column(JSON, nullable=True)   # None = all users; list of tg user_id
    note = Column(String(500), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    redemptions = relationship("GiftCodeRedemption", back_populates="gift_code", cascade="all, delete-orphan")


class GiftCodeRedemption(Base):
    __tablename__ = "gift_code_redemptions"
    # A user can redeem a specific code only once — enforced atomically with a
    # unique index (created in db.session migrations) + IntegrityError handling.
    __table_args__ = (
        UniqueConstraint("code_id", "user_id", name="uq_gift_redemption_code_user"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    code_id = Column(Integer, ForeignKey("gift_codes.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(BigInteger, nullable=False, index=True)
    coins_awarded = Column(Integer, nullable=False)
    redeemed_at = Column(DateTime, default=datetime.datetime.utcnow)

    gift_code = relationship("GiftCode", back_populates="redemptions")


class BotActivityLog(Base):
    __tablename__ = "bot_activity_logs"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, nullable=False, index=True)
    activity_type = Column(String(50), nullable=False, index=True)  # search, coin_deduct, coin_add, gift_code, referral_reward, admin_adjustment, ban, unban
    details = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, index=True)


class AdminAuditLog(Base):
    """Audit trail of every privileged dashboard/API action (admin panel)."""
    __tablename__ = "admin_audit_logs"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=True, index=True)
    username = Column(String(100), nullable=True)
    action = Column(String(100), nullable=False, index=True)  # e.g. token.create, bot.settings.update, dataset.delete
    target_type = Column(String(50), nullable=True)           # e.g. token, dataset, bot_user, bot_settings
    target_id = Column(String(100), nullable=True)
    detail = Column(JSON, nullable=True)
    ip_address = Column(String(64), nullable=True)
    status_code = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, index=True)


class ForcedJoinVerificationLog(Base):
    __tablename__ = "forced_join_verification_logs"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, nullable=False, index=True)
    chat_id = Column(String(100), nullable=False, index=True)
    channel_title = Column(String(255), nullable=True)
    invite_link = Column(String(500), nullable=True)
    verified_at = Column(DateTime, default=datetime.datetime.utcnow, index=True)


class PaymentSettings(Base):
    """Singleton row (id=1) holding the OxaPay gateway configuration."""
    __tablename__ = "payment_settings"

    id = Column(Integer, primary_key=True, default=1)
    is_enabled = Column(Boolean, default=False, nullable=False)
    # Write-only secret: the dashboard never receives the raw key back.
    merchant_api_key = Column(String(255), nullable=True, default="")
    sandbox = Column(Boolean, default=False, nullable=False)
    currency = Column(String(10), default="USD", nullable=False)
    # Public base URL used to build the OxaPay callback_url; empty falls back
    # to settings.PUBLIC_API_BASE_URL from the .env configuration.
    callback_base_url = Column(String(512), nullable=True, default="")
    # Where the payer is redirected after payment (e.g. the Telegram bot deep link).
    return_url = Column(String(512), nullable=True, default="")

    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(
        DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow
    )


class PaymentPackage(Base):
    """Buyable coin package configured by the admin in the dashboard."""
    __tablename__ = "payment_packages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False)
    coins = Column(Integer, nullable=False)          # coins granted after purchase
    price = Column(Float, nullable=False)            # price charged via OxaPay
    currency = Column(String(10), nullable=True)     # overrides PaymentSettings.currency when set
    description = Column(String(500), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    sort_order = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(
        DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow
    )

    transactions = relationship("PaymentTransaction", back_populates="package")


class PaymentTransaction(Base):
    """
    One OxaPay payment session. Package name/coins/price are snapshotted at
    creation time so later package edits/deletions never rewrite history.
    Status mirrors OxaPay's lifecycle (lowercase): pending, new, waiting,
    paying, paid, manual_accept, underpaid, refunding, refunded, expired —
    plus locally-set 'canceled'.
    """
    __tablename__ = "payment_transactions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    order_id = Column(String(100), unique=True, index=True, nullable=False)
    track_id = Column(String(100), unique=True, index=True, nullable=True)  # OxaPay session id
    user_id = Column(BigInteger, nullable=False, index=True)
    package_id = Column(
        Integer, ForeignKey("payment_packages.id", ondelete="SET NULL"), nullable=True
    )
    package_name = Column(String(255), nullable=False)
    coins = Column(Integer, nullable=False)
    amount = Column(Float, nullable=False)
    currency = Column(String(10), default="USD", nullable=False)
    status = Column(String(30), default="pending", nullable=False, index=True)
    payment_url = Column(String(1024), nullable=True)
    paid_amount = Column(Float, nullable=True)
    meta = Column(JSON, nullable=True)               # webhook payloads / tx hashes / network info
    canceled_by = Column(Integer, nullable=True)     # admin user id (local cancel)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, index=True)
    updated_at = Column(
        DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow
    )
    paid_at = Column(DateTime, nullable=True, index=True)
    expires_at = Column(DateTime, nullable=True)

    package = relationship("PaymentPackage", back_populates="transactions")

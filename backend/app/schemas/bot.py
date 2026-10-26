from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class BotSettingsResponse(BaseModel):
    is_enabled: bool = False
    # Secrets are write-only: the API returns "" for the raw fields plus a
    # masked preview so the admin can see *that* a token is configured
    # without the dashboard ever holding the real value.
    bot_token: str = ""
    bot_token_masked: str = ""
    api_id: Optional[int] = None
    api_hash: str = ""
    api_hash_masked: str = ""
    allowed_datasets: List[str] = Field(default_factory=list)
    dataset_fields: Dict[str, List[str]] = Field(default_factory=dict)
    dataset_display_fields: Dict[str, List[str]] = Field(default_factory=dict)
    # Admin-defined display aliases per visible field: {dataset_id: {col: "Alias"}}
    dataset_field_aliases: Dict[str, Dict[str, str]] = Field(default_factory=dict)

    # Economy & Wallet
    initial_user_coins: int = 100
    referral_reward_coins: int = 10
    default_field_cost: int = 5
    dataset_field_costs: Dict[str, Dict[str, int]] = Field(default_factory=dict)
    search_cache_max_records: int = 15
    search_cache_ttl_minutes: int = 10

    # Forced Join via Official Telegram Bot API (HTTP)
    forced_join_enabled: bool = False
    forced_join_bot_token: str = ""
    forced_join_bot_token_masked: str = ""
    forced_join_api_endpoint: str = "https://api.telegram.org"
    forced_join_channels: List[Dict[str, Any]] = Field(default_factory=list)

    # Protected Result Display Bot (official Bot API, protect_content)
    result_bot_enabled: bool = False
    result_bot_token: str = ""
    result_bot_token_masked: str = ""
    result_bot_username: str = ""
    result_bot_api_endpoint: str = "https://api.telegram.org"

    # Runtime info
    is_running: bool = False
    bot_info: Optional[Dict[str, Any]] = None
    last_error: Optional[str] = None


class BotBroadcastRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000, description="Message text (HTML not allowed)")
    only_active: bool = Field(True, description="Send only to users active in the last 30 days")


class BotDirectMessageRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)


class BotBroadcastResponse(BaseModel):
    success: bool
    queued: int = 0
    sent: int = 0
    failed: int = 0
    error: Optional[str] = None


class BotRuntimeStatsResponse(BaseModel):
    is_running: bool
    result_bot_running: bool = False
    uptime_seconds: Optional[int] = None
    events: Dict[str, int] = Field(default_factory=dict)


class UpdateBotSettingsRequest(BaseModel):
    is_enabled: bool = False
    bot_token: Optional[str] = None
    api_id: Optional[int] = None
    api_hash: Optional[str] = None
    allowed_datasets: Optional[List[str]] = None
    dataset_fields: Optional[Dict[str, List[str]]] = None
    dataset_display_fields: Optional[Dict[str, List[str]]] = None
    dataset_field_aliases: Optional[Dict[str, Dict[str, str]]] = None

    initial_user_coins: Optional[int] = None
    referral_reward_coins: Optional[int] = None
    default_field_cost: Optional[int] = None
    dataset_field_costs: Optional[Dict[str, Dict[str, int]]] = None
    search_cache_max_records: Optional[int] = None
    search_cache_ttl_minutes: Optional[int] = None

    forced_join_enabled: Optional[bool] = None
    forced_join_bot_token: Optional[str] = None
    forced_join_api_endpoint: Optional[str] = None
    forced_join_channels: Optional[List[Dict[str, Any]]] = None

    result_bot_enabled: Optional[bool] = None
    result_bot_token: Optional[str] = None
    result_bot_api_endpoint: Optional[str] = None


class TestBotConnectionRequest(BaseModel):
    # Write-only secrets: bot_token may be empty when use_stored=True — the
    # test then runs against the token already saved in BotSettings.
    bot_token: Optional[str] = None
    api_id: Optional[int] = None
    api_hash: Optional[str] = None
    use_stored: bool = False


class TestBotConnectionResponse(BaseModel):
    success: bool
    bot_info: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class AddForcedJoinChannelRequest(BaseModel):
    channel: str = Field(..., description="Channel @username, t.me link, or chat_id (e.g. -100...)")


class AddForcedJoinChannelResponse(BaseModel):
    success: bool
    channel: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


# ================= BOT USERS =================

class BotUserResponse(BaseModel):
    user_id: int
    first_name: Optional[str] = ""
    username: Optional[str] = None
    coins: int = 0
    total_spent_coins: int = 0
    invited_by: Optional[int] = None
    referral_count: int = 0
    lang: str = "fa"
    has_started: bool = False
    is_banned: bool = False
    banned_until: Optional[str] = None
    is_exempt_from_forced_join: bool = False
    allowed_datasets: Optional[List[str]] = None
    created_at: Optional[str] = None
    last_active_at: Optional[str] = None


class UpdateBotUserRequest(BaseModel):
    coins: Optional[int] = None
    coin_adjustment: Optional[int] = None
    is_banned: Optional[bool] = None
    banned_until: Optional[str] = None
    is_exempt_from_forced_join: Optional[bool] = None
    allowed_datasets: Optional[List[str]] = None


class BulkBotUserActionRequest(BaseModel):
    user_ids: List[int]
    action: str = Field(..., description="ban | unban | add_coins | deduct_coins | set_coins | exempt_fjoin | unexempt_fjoin | timed_ban")
    amount: Optional[int] = 0
    banned_until: Optional[str] = None


# ================= AUDIT / ACTIVITY LOGS =================

class BotActivityLogResponse(BaseModel):
    id: int
    user_id: int
    activity_type: str
    details: Optional[Dict[str, Any]] = None
    created_at: Optional[str] = None


# ================= GIFT CODES =================

class GiftCodeCreateRequest(BaseModel):
    code: Optional[str] = None
    coins: int = 10
    max_uses: Optional[int] = None
    expires_at: Optional[str] = None
    allowed_user_ids: Optional[List[int]] = None
    note: Optional[str] = None
    is_active: bool = True


class GiftCodeUpdateRequest(BaseModel):
    coins: Optional[int] = None
    max_uses: Optional[int] = None
    expires_at: Optional[str] = None
    allowed_user_ids: Optional[List[int]] = None
    note: Optional[str] = None
    is_active: Optional[bool] = None


class GiftCodeResponse(BaseModel):
    id: int
    code: str
    coins: int
    max_uses: Optional[int] = None
    used_count: int = 0
    expires_at: Optional[str] = None
    allowed_user_ids: Optional[List[int]] = None
    note: Optional[str] = None
    is_active: bool = True
    created_at: Optional[str] = None


class GiftCodeRedemptionResponse(BaseModel):
    id: int
    user_id: int
    first_name: Optional[str] = ""
    username: Optional[str] = ""
    coins_awarded: int
    redeemed_at: Optional[str] = None

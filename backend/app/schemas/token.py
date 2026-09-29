from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field


class CreateTokenRequest(BaseModel):
    name: str = Field(..., min_length=2, description="Token name or purpose")
    allowed_datasets: Optional[List[str]] = Field(
        None, description="List of allowed dataset_ids. If empty/null, allows all datasets."
    )
    rate_limit_hourly: Optional[int] = Field(
        0, ge=0, description="Max requests per hour (0 = unlimited)"
    )
    rate_limit_daily: Optional[int] = Field(
        0, ge=0, description="Max requests per day (0 = unlimited)"
    )
    rate_limit_weekly: Optional[int] = Field(
        0, ge=0, description="Max requests per week (0 = unlimited)"
    )
    unlimited_rate_limits: Optional[bool] = Field(
        False, description="If true, sets hourly/daily/weekly limits to 0 (unlimited)"
    )
    expires_at: Optional[datetime] = None


class UpdateTokenRequest(BaseModel):
    name: Optional[str] = None
    api_key: Optional[str] = Field(None, description="Update or set raw API key")
    is_active: Optional[bool] = None
    allowed_datasets: Optional[List[str]] = None
    rate_limit_hourly: Optional[int] = Field(None, ge=0)
    rate_limit_daily: Optional[int] = Field(None, ge=0)
    rate_limit_weekly: Optional[int] = Field(None, ge=0)
    unlimited_rate_limits: Optional[bool] = Field(
        None, description="If true, sets all rate limits to 0 (unlimited)"
    )
    expires_at: Optional[datetime] = None


class TokenResponse(BaseModel):
    id: int
    token_uuid: str
    api_key_prefix: str
    api_key: Optional[str] = None
    name: str
    is_active: bool
    allowed_datasets: Optional[List[str]] = None
    rate_limit_hourly: Optional[int] = 0
    rate_limit_daily: Optional[int] = 0
    rate_limit_weekly: Optional[int] = 0
    is_unlimited: bool = False
    expires_at: Optional[datetime] = None
    created_at: datetime
    last_used_at: Optional[datetime] = None
    total_requests: int = 0
    current_hourly_usage: int = 0
    current_daily_usage: int = 0
    current_weekly_usage: int = 0
    remaining_hourly: Optional[int] = None
    remaining_daily: Optional[int] = None
    remaining_weekly: Optional[int] = None

    class Config:
        from_attributes = True


class TokenCreateResponse(TokenResponse):
    api_key: str = Field(
        ...,
        description="The secret API key for searching",
    )
    sample_search_url: str
    sample_curl_command: str


class BulkTokenActionRequest(BaseModel):
    action: str = Field(..., pattern="^(activate|deactivate|delete)$", description="Bulk action to perform")
    token_ids: List[int] = Field(..., min_length=1, description="List of token database IDs")


class TokenDetailResponse(BaseModel):
    token: TokenResponse
    recent_searches: List[Dict[str, Any]] = Field(
        default_factory=list, description="Up to last 100 searches within 24 hours"
    )
    hourly_traffic: List[Dict[str, Any]] = Field(
        default_factory=list, description="24-hour graph traffic points [{hour, queries}]"
    )
    status_distribution: Dict[str, int] = Field(
        default_factory=dict, description="Count of HTTP 200 vs 429"
    )
    avg_latency_ms: float = 0.0
    client_detail_url: str = ""
    client_usage_url: str = ""
    sample_search_url: str = ""
    sample_curl_command: str = ""


class TokenUsageDocResponse(BaseModel):
    token: TokenResponse
    api_base_url: str
    available_datasets: List[Dict[str, Any]] = Field(default_factory=list)
    client_detail_url: str = ""
    sample_curl_get: str = ""
    sample_curl_post: str = ""
    sample_python_requests: str = ""
    sample_javascript_fetch: str = ""

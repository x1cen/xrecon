from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


# ================= SETTINGS =================

class PaymentSettingsResponse(BaseModel):
    is_enabled: bool = False
    # Write-only secret: the API returns "" for the raw key plus a masked
    # preview so the panel can show *that* a key is stored without ever
    # holding the real value.
    merchant_api_key: str = ""
    merchant_api_key_masked: str = ""
    sandbox: bool = False
    currency: str = "USD"
    callback_base_url: str = ""
    # Fully computed webhook endpoint URL sent to OxaPay (informational).
    webhook_url: str = ""
    return_url: str = ""


class UpdatePaymentSettingsRequest(BaseModel):
    is_enabled: Optional[bool] = None
    merchant_api_key: Optional[str] = None
    sandbox: Optional[bool] = None
    currency: Optional[str] = None
    callback_base_url: Optional[str] = None
    return_url: Optional[str] = None


class TestOxapayRequest(BaseModel):
    # Write-only: empty when use_stored=True — the probe then runs against
    # the key already saved in PaymentSettings.
    merchant_api_key: Optional[str] = None
    use_stored: bool = False


class TestOxapayResponse(BaseModel):
    success: bool
    message: str = ""
    payments_total: Optional[int] = None


# ================= PACKAGES =================

class PaymentPackageCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    coins: int = Field(..., ge=1)
    price: float = Field(..., gt=0)
    currency: Optional[str] = None
    description: Optional[str] = None
    is_active: bool = True
    sort_order: int = 0


class PaymentPackageUpdateRequest(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    coins: Optional[int] = Field(None, ge=1)
    price: Optional[float] = Field(None, gt=0)
    currency: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None
    sort_order: Optional[int] = None


class PaymentPackageResponse(BaseModel):
    id: int
    name: str
    coins: int
    price: float
    currency: Optional[str] = None
    description: Optional[str] = None
    is_active: bool = True
    sort_order: int = 0
    created_at: Optional[str] = None


# ================= TRANSACTIONS =================

class PaymentTransactionResponse(BaseModel):
    id: int
    order_id: str
    track_id: Optional[str] = None
    user_id: int
    user_first_name: str = ""
    user_username: Optional[str] = ""
    package_id: Optional[int] = None
    package_name: str
    coins: int
    amount: float
    currency: str
    status: str
    payment_url: Optional[str] = None
    paid_amount: Optional[float] = None
    canceled_by: Optional[int] = None
    meta: Optional[Dict[str, Any]] = None
    created_at: Optional[str] = None
    paid_at: Optional[str] = None
    expires_at: Optional[str] = None


class PaymentStatsResponse(BaseModel):
    revenue: float = 0.0
    paid_count: int = 0
    open_count: int = 0
    canceled_count: int = 0
    expired_count: int = 0
    coins_sold: int = 0
    unique_buyers: int = 0
    avg_order: float = 0.0
    total_count: int = 0
    status_counts: List[Dict[str, Any]] = Field(default_factory=list)
    daily: List[Dict[str, Any]] = Field(default_factory=list)
    top_packages: List[Dict[str, Any]] = Field(default_factory=list)


class PaymentActionResponse(BaseModel):
    success: bool
    message: Optional[str] = None
    status: Optional[str] = None
    granted: Optional[bool] = None

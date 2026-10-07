"""
OxaPay merchant API client (crypto payment gateway, https://oxapay.com).

- Invoice creation:  POST {API_BASE}/payment/invoice   -> payment_url + track_id
- Payment lookup:    GET  {API_BASE}/payment/{track_id}
- Payment history:   GET  {API_BASE}/payment
- Webhook IPN:       OxaPay POSTs JSON to our callback_url and signs the raw
  body with HMAC-SHA512(merchant_api_key) delivered in the `HMAC` header.
"""
import hashlib
import hmac
import logging
from typing import Any, Dict, Optional

import httpx

logger = logging.getLogger("xrecon.payments")

OXAPAY_API_BASE = "https://api.oxapay.com/v1"
REQUEST_TIMEOUT_SECONDS = 25.0


class OxapayError(Exception):
    """Raised when the OxaPay API returns an error envelope or is unreachable."""

    def __init__(self, message: str, status: Optional[int] = None, error: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.message = message
        self.status = status
        self.error = error or {}


def _parse_envelope(payload: Dict[str, Any], http_status: int) -> Dict[str, Any]:
    """Validate the standard OxaPay response envelope and return the `data` object."""
    if not isinstance(payload, dict):
        raise OxapayError("Invalid response from OxaPay.", http_status)

    api_status = payload.get("status")
    if http_status >= 400 or (api_status is not None and api_status != 200):
        err = payload.get("error") or {}
        message = (
            err.get("message")
            or payload.get("message")
            or f"OxaPay request failed (HTTP {http_status})."
        )
        raise OxapayError(message, api_status if api_status is not None else http_status, err)

    return payload.get("data") or {}


async def create_invoice(
    api_key: str,
    amount: float,
    currency: Optional[str] = None,
    order_id: Optional[str] = None,
    callback_url: Optional[str] = None,
    return_url: Optional[str] = None,
    description: Optional[str] = None,
    email: Optional[str] = None,
    lifetime: Optional[int] = None,
    sandbox: bool = False,
) -> Dict[str, Any]:
    """
    Create a hosted payment link.

    Returns the `data` object: {payment_url, track_id, expired_at, date}.
    """
    body: Dict[str, Any] = {
        "amount": round(float(amount), 2),
        "sandbox": bool(sandbox),
    }
    if currency:
        body["currency"] = currency
    if order_id:
        body["order_id"] = order_id
    if callback_url:
        body["callback_url"] = callback_url
    if return_url:
        body["return_url"] = return_url
    if description:
        body["description"] = description
    if email:
        body["email"] = email
    if lifetime and 15 <= int(lifetime) <= 2880:
        body["lifetime"] = int(lifetime)

    try:
        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS) as client:
            resp = await client.post(
                f"{OXAPAY_API_BASE}/payment/invoice",
                json=body,
                headers={"merchant_api_key": api_key, "Content-Type": "application/json"},
            )
        data = resp.json()
    except httpx.HTTPError as e:
        logger.warning(f"OxaPay create_invoice request failed: {e}")
        raise OxapayError(f"Could not reach OxaPay: {e.__class__.__name__}")

    return _parse_envelope(data, resp.status_code)


async def get_payment(api_key: str, track_id: str) -> Dict[str, Any]:
    """Fetch the latest payment status/details for a track_id."""
    try:
        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS) as client:
            resp = await client.get(
                f"{OXAPAY_API_BASE}/payment/{track_id}",
                headers={"merchant_api_key": api_key, "Content-Type": "application/json"},
            )
        data = resp.json()
    except httpx.HTTPError as e:
        logger.warning(f"OxaPay get_payment request failed: {e}")
        raise OxapayError(f"Could not reach OxaPay: {e.__class__.__name__}")

    return _parse_envelope(data, resp.status_code)


async def list_payments(api_key: str, page: int = 1, size: int = 1) -> Dict[str, Any]:
    """
    Fetch payment history (used as a cheap API-key validation probe).
    Returns the `data` object: {meta: {page, last_page, total}, list: [...]}.
    """
    try:
        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS) as client:
            resp = await client.get(
                f"{OXAPAY_API_BASE}/payment",
                params={"page": max(1, int(page)), "size": max(1, min(int(size), 200))},
                headers={"merchant_api_key": api_key, "Content-Type": "application/json"},
            )
        data = resp.json()
    except httpx.HTTPError as e:
        logger.warning(f"OxaPay list_payments request failed: {e}")
        raise OxapayError(f"Could not reach OxaPay: {e.__class__.__name__}")

    return _parse_envelope(data, resp.status_code)


def verify_webhook_signature(raw_body: bytes, signature: str, api_key: str) -> bool:
    """
    Validate the `HMAC` header: HMAC-SHA512 hex digest of the raw POST body
    keyed with the merchant API key. Comparison is case-insensitive and
    constant-time.
    """
    if not raw_body or not api_key or not signature:
        return False
    computed = hmac.new(api_key.encode("utf-8"), raw_body, hashlib.sha512).hexdigest()
    provided = signature.strip().lower()
    return hmac.compare_digest(computed, provided)

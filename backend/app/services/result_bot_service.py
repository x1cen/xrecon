"""
Protected Result Display Bot service (Official Telegram Bot API / HTTP).
Delivers search results through a separate, dedicated bot with
protect_content=True (Telegram-side protection: no forward, no copy).
"""
import logging
from typing import Optional, Tuple, Dict, Any
import httpx

logger = logging.getLogger("xrecon.result_bot")


async def get_result_bot_me(bot_token: str, endpoint: str = "https://api.telegram.org") -> Tuple[bool, Optional[Dict[str, Any]], Optional[str]]:
    """Verify result bot token and fetch its identity via getMe."""
    token = (bot_token or "").strip()
    if not token:
        return False, None, "Result bot token cannot be empty."

    base = (endpoint or "https://api.telegram.org").rstrip("/")
    url = f"{base}/bot{token}/getMe"
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(url)
            data = resp.json()
            if data.get("ok"):
                return True, data.get("result"), None
            return False, None, data.get("description", "Failed to connect to Telegram Bot API.")
    except Exception as e:
        return False, None, str(e)


async def send_protected_result(
    bot_token: str,
    chat_id: int,
    html_text: str,
    endpoint: str = "https://api.telegram.org",
) -> Tuple[bool, Optional[str], Optional[Dict[str, Any]]]:
    """
    Send a search-result message through the dedicated result bot using
    the official Telegram Bot API with protect_content=True.

    protect_content=True makes the message protected in official clients:
    it CANNOT be forwarded and CANNOT be copied/saved by the receiver.

    Returns (ok, error_description, api_result).
    """
    token = (bot_token or "").strip()
    if not token:
        return False, "Result bot token is not configured.", None

    base = (endpoint or "https://api.telegram.org").rstrip("/")
    url = f"{base}/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": html_text,
        "parse_mode": "HTML",
        "protect_content": True,           # no forward + no copy (Telegram-side)
        "disable_web_page_preview": True,
    }

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(url, json=payload)
            data = resp.json()
            if data.get("ok"):
                return True, None, data.get("result")
            return False, data.get("description", "Telegram API error"), data
    except Exception as e:
        logger.warning(f"Result bot send error for chat {chat_id}: {e}")
        return False, str(e), None

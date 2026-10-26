"""
Core Bot Manager for XRecon Telegram Search Bot.
Handles lifecycle (start/stop/restart), Kurigram event dispatching,
interactive multi-dataset selection, anti-bot emoji captcha, ClickHouse queries,
coin wallet economy, progressive rate-limiting, and official Bot API forced-join.
"""
import asyncio
import datetime
import hashlib
import io
import json
import logging
import os
import re
import time
from typing import Dict, Any, List, Optional, Tuple, Union

try:
    import kurigram as pyrogram
    from kurigram import enums
except ImportError:
    import pyrogram
    from pyrogram import enums

from pyrogram import Client, filters
from pyrogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from sqlalchemy import select

from app.db.session import AsyncSessionLocal
from app.db.models import BotSettings, Dataset, BotUser
from app.services.clickhouse_service import search_clickhouse_async
from app.services.bot_user_service import (
    get_bot_user,
    get_or_create_bot_user,
    complete_referral_reward,
    has_pending_referral,
    get_user_coins,
    deduct_search_cost,
    calculate_query_cost,
)
from app.services.forced_join_service import (
    get_unjoined_channels,
    check_user_channel_membership,
)
from app.services.result_token_service import generate_result_token
from app.services.gift_code_service import redeem_gift_code
from app.services.bot_log_service import log_bot_activity
from app.input_utils import validate_search_query
from app.bot.i18n import t
from app.bot.captcha import generate_captcha_data, render_captcha_image
from app.bot.service import BotStateService, format_duration, _store_set, _store_get, _store_del
from app.bot.keyboards import (
    BTN_PRIMARY,
    BTN_SUCCESS,
    BTN_DANGER,
    BTN_DEFAULT,
    build_language_keyboard,
    build_start_menu_keyboard,
    build_datasets_keyboard,
    build_fields_keyboard,
    build_query_input_keyboard,
    build_forced_join_keyboard,
    build_wallet_keyboard,
    build_captcha_keyboard,
    build_results_keyboard,
    build_result_link_keyboard,
    build_packages_keyboard,
    build_package_pay_keyboard,
    build_payment_status_keyboard,
    build_payment_history_keyboard,
)
from app.services.result_bot_service import send_protected_result
from app.services.redis_service import incr_bot_event
from app.services.payment_service import (
    cancel_transaction,
    create_package_invoice,
    get_transaction_by_order_id,
    get_transaction,
    list_active_packages,
    list_user_transactions,
    resync_transaction,
)
from app.bot.aliases import alias_map

logger = logging.getLogger("xrecon.bot")


def _clean_alert_text(text: str) -> str:
    """
    Strips Markdown and HTML formatting for Telegram callback popup alerts,
    since Telegram native show_alert only supports plain text without formatting.
    """
    if not text:
        return ""
    # Strip HTML tags
    clean = re.sub(r"<[^>]+>", "", text)
    # Strip markdown links: [label](url) -> label
    clean = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", clean)
    # Strip bold, italic, code, strikethrough markdown
    clean = clean.replace("**", "").replace("*", "").replace("__", "").replace("_", "").replace("`", "").replace("~", "")
    return clean.strip()


# Payment status -> display emoji (labels come from i18n pay_status_{status})
PAYMENT_STATUS_EMOJI = {
    "pending": "⏳",
    "new": "⏳",
    "waiting": "⏳",
    "paying": "💳",
    "paid": "✅",
    "manual_accept": "✅",
    "underpaid": "⚠️",
    "refunding": "↩️",
    "refunded": "↩️",
    "expired": "⛔",
    "canceled": "❌",
    "failed": "❌",
}


def payment_status_display(status: str, lang: str) -> Tuple[str, str]:
    """(emoji, localized label) for a normalized payment status."""
    status = (status or "pending").lower()
    emoji = PAYMENT_STATUS_EMOJI.get(status, "•")
    label = t(f"pay_status_{status}", lang=lang)
    return emoji, label


class BotManager:
    _instance: Optional["BotManager"] = None

    def __init__(self):
        self.app: Optional[Client] = None
        self.is_running: bool = False
        self.bot_info: Optional[Dict[str, Any]] = None
        self.last_error: Optional[str] = None
        self._lock = asyncio.Lock()
        self._bot_task: Optional[asyncio.Task] = None

    @classmethod
    def get_instance(cls) -> "BotManager":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    # ================= LIFECYCLE MANAGEMENT =================

    async def get_settings(self) -> Optional[BotSettings]:
        """Fetch current bot settings from PostgreSQL."""
        try:
            async with AsyncSessionLocal() as db:
                res = await db.execute(select(BotSettings).where(BotSettings.id == 1))
                return res.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error reading BotSettings: {e}")
            return None

    async def get_allowed_datasets(self, user_id: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Fetch datasets permitted by admin in BotSettings.
        If user_id is provided and the user has a custom allowed_datasets restriction,
        the returned list is filtered to only include those allowed for this specific user.
        """
        settings = await self.get_settings()
        allowed_ids = set(settings.allowed_datasets or []) if settings else set()
        fields_map = (settings.dataset_fields or {}) if settings else {}

        if user_id:
            try:
                async with AsyncSessionLocal() as db:
                    res = await db.execute(select(BotUser.allowed_datasets).where(BotUser.user_id == user_id))
                    user_custom = res.scalar_one_or_none()
                    if user_custom and isinstance(user_custom, list) and len(user_custom) > 0:
                        allowed_ids = allowed_ids.intersection(set(user_custom))
            except Exception as e:
                logger.warning(f"Error checking user allowed_datasets for {user_id}: {e}")

        async with AsyncSessionLocal() as db:
            res = await db.execute(
                select(Dataset)
                .where(Dataset.status == "ready")
                .order_by(Dataset.created_at.desc())
            )
            all_ready = res.scalars().all()

        if not allowed_ids:
            return []

        output = []
        for ds in all_ready:
            if ds.dataset_id not in allowed_ids:
                continue

            # Filter searchable fields if admin specified custom fields
            custom_fields = fields_map.get(ds.dataset_id)
            if custom_fields:
                searchable_cols = [c for c in (ds.indexed_columns or []) if c in custom_fields]
            else:
                # Default to smart unique identifier fields (e.g. phone, national code, username, id)
                all_cols = list(ds.indexed_columns or [])
                unique_keywords = ["phone", "mobile", "tel", "national", "code", "id", "card", "account", "user", "name", "mail", "identity", "serial"]
                matched = [c for c in all_cols if any(k in c.lower() for k in unique_keywords)]
                searchable_cols = matched if matched else all_cols

            output.append({
                "dataset_id": ds.dataset_id,
                "display_name": ds.display_name,
                "total_rows": ds.total_rows,
                "clickhouse_table": ds.clickhouse_table,
                "indexed_columns": searchable_cols,
                "display_columns": ds.display_columns or [],
            })
        return output

    async def start(self) -> bool:
        """Start the bot client if enabled in settings."""
        async with self._lock:
            if self.is_running:
                logger.info("Bot is already running.")
                return True

            settings = await self.get_settings()
            if not settings or not settings.is_enabled:
                logger.info("Bot is disabled in settings. Skipping start.")
                return False

            if not settings.bot_token or not settings.bot_token.strip():
                self.last_error = "Bot token is empty."
                logger.warning("Cannot start bot: bot_token is empty.")
                return False

            bot_token = settings.bot_token.strip()
            # If api_id / api_hash are not set, use default Pyrogram test credentials
            api_id = settings.api_id or 2040
            api_hash = settings.api_hash or "b18441a1ff607e10a989891a5462e627"

            try:
                # Persistent on-disk SQLite session per bot token (NO in_memory, NO session string)
                # Reuses established auth key to eliminate Telegram 420 FLOOD_WAIT
                sessions_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "sessions"))
                os.makedirs(sessions_dir, exist_ok=True)
                import hashlib
                token_prefix = bot_token.split(":")[0] if ":" in bot_token else "bot"
                token_hash = hashlib.sha256(bot_token.encode()).hexdigest()[:8]
                session_name = os.path.join(sessions_dir, f"search_bot_{token_prefix}_{token_hash}")

                self.app = Client(
                    name=session_name,
                    api_id=api_id,
                    api_hash=api_hash,
                    bot_token=bot_token,
                )

                self._register_handlers()
                await self.app.start()

                me = await self.app.get_me()
                self.bot_info = {
                    "id": me.id,
                    "first_name": me.first_name,
                    "username": me.username,
                    "is_bot": me.is_bot,
                }
                self.is_running = True
                self.last_error = None
                logger.info(f"Telegram Bot started successfully as @{me.username} (ID: {me.id})")
                return True
            except Exception as e:
                self.is_running = False
                self.last_error = str(e)
                logger.exception(f"Failed to start Telegram Bot: {e}")
                return False

    async def stop(self) -> None:
        """Stop the bot client."""
        async with self._lock:
            if self.app and self.is_running:
                try:
                    await self.app.stop()
                    logger.info("Telegram Bot stopped.")
                except Exception as e:
                    logger.warning(f"Error stopping bot: {e}")
            self.app = None
            self.is_running = False
            self.bot_info = None

    async def restart(self) -> bool:
        """Restart the bot with updated settings."""
        await self.stop()
        return await self.start()

    def get_status(self) -> Dict[str, Any]:
        """Return runtime status for dashboard API."""
        return {
            "is_running": self.is_running,
            "bot_info": self.bot_info,
            "last_error": self.last_error,
        }

    async def send_admin_broadcast(
        self,
        text: str,
        only_active: bool = True,
        progress_every: int = 200,
    ) -> Dict[str, Any]:
        """
        Admin-controlled announcement: sends `text` to bot users via the main
        bot client. Rate limited (~14 msg/s) with FloodWait backoff.

        Returns {"queued", "sent", "failed"}; raises RuntimeError when the bot
        is not running (admins get a clean error instead of a silent no-op).
        """
        if not self.app or not self.is_running:
            raise RuntimeError("Bot is not running")

        cutoff = datetime.datetime.utcnow() - datetime.timedelta(days=30)
        async with AsyncSessionLocal() as db:
            q = (
                select(BotUser.user_id)
                .where(BotUser.has_started == True)  # noqa: E712
                .where(BotUser.is_banned == False)  # noqa: E712
            )
            if only_active:
                q = q.where(BotUser.last_active_at >= cutoff)
            res = await db.execute(q.order_by(BotUser.user_id))
            user_ids = [row[0] for row in res.all()]

        sent = 0
        failed = 0
        queued = len(user_ids)
        for i, uid in enumerate(user_ids, start=1):
            try:
                await self.app.send_message(chat_id=uid, text=text, disable_web_page_preview=True)
                sent += 1
            except Exception as e:
                failed += 1
                msg = str(e)
                # Respect Telegram FloodWait: sleep the requested delay once.
                m = re.search(r"FLOOD_WAIT_(\d+)", msg)
                if m:
                    try:
                        await asyncio.sleep(min(int(m.group(1)), 60))
                    except Exception:
                        pass
                logger.warning(f"Broadcast to {uid} failed: {e}")
            if i % 15 == 0:
                await asyncio.sleep(1.0)  # ~14 msg/s sustained
            if progress_every and i % progress_every == 0:
                logger.info(f"Broadcast progress: {i}/{queued} (sent={sent}, failed={failed})")
        logger.info(f"Broadcast finished: queued={queued} sent={sent} failed={failed}")
        return {"queued": queued, "sent": sent, "failed": failed}

    async def send_admin_dm(self, user_id: int, text: str) -> Tuple[bool, Optional[str]]:
        """Direct message a single bot user from the admin dashboard."""
        if not self.app or not self.is_running:
            raise RuntimeError("Bot is not running")
        try:
            await self.app.send_message(chat_id=user_id, text=text, disable_web_page_preview=True)
            return True, None
        except Exception as e:
            return False, str(e)

    async def send_admin_document(
        self, user_id: int, file_path: str, caption: str = ""
    ) -> Tuple[bool, Optional[str]]:
        """Send a file (e.g. database backup archive) to the admin's Telegram ID."""
        if not self.app or not self.is_running:
            raise RuntimeError("Bot is not running")
        try:
            await self.app.send_document(
                chat_id=user_id,
                document=file_path,
                caption=caption or None,
                force_document=True,
            )
            return True, None
        except Exception as e:
            return False, str(e)

    # ================= FORCED JOIN VERIFICATION =================

    async def _check_forced_join(self, user_id: int, message_or_cq, send_prompt: bool = True) -> bool:
        """
        Verifies if user has joined all required channels.
        Uses official Telegram Bot API (HTTP / httpx) and 15-minute Redis caching.
        Returns True if verified, exempt, or not required; False if user must join.
        """
        # Exemption check: if user is exempt by admin, bypass check immediately
        cached_exempt = _store_get(f"bot:fjoin_exempt:{user_id}")
        if cached_exempt == "1":
            return True
        elif cached_exempt is None:
            try:
                async with AsyncSessionLocal() as db:
                    res = await db.execute(
                        select(BotUser.is_exempt_from_forced_join).where(BotUser.user_id == user_id)
                    )
                    is_ex = res.scalar_one_or_none()
                    if is_ex:
                        _store_set(f"bot:fjoin_exempt:{user_id}", "1", ex=600)
                        return True
                    else:
                        _store_set(f"bot:fjoin_exempt:{user_id}", "0", ex=600)
            except Exception:
                pass

        settings = await self.get_settings()
        if not settings or not settings.forced_join_enabled:
            return True

        channels = settings.forced_join_channels or []
        if not channels:
            return True

        token = settings.forced_join_bot_token or settings.bot_token
        if not token:
            return True

        endpoint = settings.forced_join_api_endpoint or "https://api.telegram.org"
        unjoined = await get_unjoined_channels(user_id, channels, token, endpoint)

        if unjoined:
            incr_bot_event("forced_join_blocks")
            if send_prompt:
                lang = BotStateService.get_user_lang(user_id)
                text = t("forced_join_prompt", lang=lang)
                kb = build_forced_join_keyboard(unjoined, lang=lang)

                if isinstance(message_or_cq, Message):
                    await message_or_cq.reply_text(text, reply_markup=kb)
                elif isinstance(message_or_cq, CallbackQuery):
                    try:
                        await message_or_cq.message.edit_text(text, reply_markup=kb)
                    except Exception:
                        pass
            return False

        return True

    async def _send_onboarding_captcha(
        self,
        message_or_cq: Union[Message, CallbackQuery],
        user_id: int,
        lang: str,
    ) -> None:
        """
        Send anti-bot visual emoji captcha for new users entering via referral.
        Upon solving, user will proceed to forced-join check and referral reward will be awarded.
        """
        is_banned, remaining_sec = BotStateService.is_user_banned(user_id)
        if is_banned:
            dur_str = format_duration(remaining_sec, lang=lang)
            text = t("captcha_banned", lang=lang, duration=dur_str)
            try:
                await self.app.send_message(chat_id=user_id, text=text)
            except Exception:
                pass
            return

        incr_bot_event("captcha_challenges")
        targets, all_12 = generate_captcha_data()
        session_token = BotStateService.create_captcha_session(
            user_id=user_id,
            targets=targets,
            all_12=all_12,
            action="onboarding",
        )

        try:
            img_bytes = render_captcha_image(targets)
            photo = io.BytesIO(img_bytes)
            photo.name = "captcha.png"
        except Exception as e:
            logger.error(f"Captcha rendering error: {e}")
            photo = None

        caption = (
            f"**{t('captcha_title', lang=lang)}**\n"
            f"{t('captcha_desc', lang=lang)}\n\n"
            f"{t('captcha_progress', lang=lang, count=0)}"
        )

        session = BotStateService.get_captcha_session(session_token)
        nonce = session.get("nonce", "") if session else ""
        kb = build_captcha_keyboard(session_token, all_12, [], nonce, lang=lang)

        if isinstance(message_or_cq, CallbackQuery):
            try:
                await message_or_cq.message.delete()
            except Exception:
                pass

        try:
            if photo:
                await self.app.send_photo(chat_id=user_id, photo=photo, caption=caption, reply_markup=kb)
            else:
                await self.app.send_message(chat_id=user_id, text=caption, reply_markup=kb)
        except Exception as e:
            logger.error(f"Error sending onboarding captcha to user {user_id}: {e}")

    async def _send_search_captcha(
        self,
        user_id: int,
        dataset_id: Optional[str],
        field: Optional[str],
        query: Optional[str],
        lang: str,
    ) -> None:
        """Re-send a fresh anti-bot visual emoji captcha for a search query after a failed attempt."""
        is_banned, remaining_sec = BotStateService.is_user_banned(user_id)
        if is_banned:
            dur_str = format_duration(remaining_sec, lang=lang)
            text = t("captcha_banned", lang=lang, duration=dur_str)
            try:
                await self.app.send_message(chat_id=user_id, text=text)
            except Exception:
                pass
            return

        incr_bot_event("captcha_challenges")
        targets, all_12 = generate_captcha_data()
        session_token = BotStateService.create_captcha_session(
            user_id=user_id,
            targets=targets,
            all_12=all_12,
            dataset_id=dataset_id,
            field=field,
            query=query,
            action="search",
        )

        try:
            img_bytes = render_captcha_image(targets)
            photo = io.BytesIO(img_bytes)
            photo.name = "captcha.png"
        except Exception as e:
            logger.error(f"Captcha rendering error: {e}")
            photo = None

        caption = (
            f"**{t('captcha_title', lang=lang)}**\n"
            f"{t('captcha_desc', lang=lang)}\n\n"
            f"{t('captcha_progress', lang=lang, count=0)}"
        )

        session = BotStateService.get_captcha_session(session_token)
        nonce = session.get("nonce", "") if session else ""
        kb = build_captcha_keyboard(session_token, all_12, [], nonce, lang=lang)

        try:
            if photo:
                await self.app.send_photo(chat_id=user_id, photo=photo, caption=caption, reply_markup=kb)
            else:
                await self.app.send_message(chat_id=user_id, text=caption, reply_markup=kb)
        except Exception as e:
            logger.error(f"Error sending search captcha to user {user_id}: {e}")

    async def _check_and_award_referral(self, user_id: int) -> None:
        """Award inviter once new user has completed captcha and forced-join."""
        rewarded = await complete_referral_reward(user_id)
        _store_del(f"bot:pending_ref:{user_id}")

        if rewarded and self.app:
            inviter_id, reward_coins, new_balance = rewarded
            try:
                inviter_lang = BotStateService.get_user_lang(inviter_id)
                msg = t(
                    "referral_reward_notify",
                    lang=inviter_lang,
                    reward=reward_coins,
                    coins=new_balance,
                )
                await self.app.send_message(chat_id=inviter_id, text=msg)
                logger.info(f"Referral reward awarded: {reward_coins} coins to inviter {inviter_id} (invited: {user_id})")
            except Exception as e:
                logger.warning(f"Could not notify inviter {inviter_id}: {e}")

    async def _is_user_admin_banned(self, user_id: int) -> bool:
        """
        Check if user has been banned by an admin in the dashboard.
        Supports both permanent bans (is_banned=True) and timed/temporary bans (banned_until > now).
        """
        cached = _store_get(f"bot:user_banned:{user_id}")
        if cached == "1":
            return True
        elif cached == "0":
            return False

        try:
            async with AsyncSessionLocal() as db:
                res = await db.execute(
                    select(BotUser.is_banned, BotUser.banned_until).where(BotUser.user_id == user_id)
                )
                row = res.first()
                if not row:
                    _store_set(f"bot:user_banned:{user_id}", "0", ex=180)
                    return False
                is_banned, banned_until = row
                now = datetime.datetime.utcnow()
                banned = bool(is_banned or (banned_until and banned_until > now))
                _store_set(f"bot:user_banned:{user_id}", "1" if banned else "0", ex=180)
                return banned
        except Exception as e:
            # Never cache on error — retry the DB on the next event so a
            # transient failure can't extend a ban bypass window.
            logger.warning(f"Error checking is_banned for {user_id}: {e}")
            return False

    # ================= DISPLAY FIELD HELPERS =================

    async def _get_display_cols(self, dataset_id: str, ds_info: Optional[Dict[str, Any]], settings: Optional[BotSettings]) -> List[str]:
        """
        Resolve visible/display fields for a dataset:
        1. Admin's explicit dataset_display_fields config (if present)
        2. Dataset's own display_columns projection
        3. Fallback: all indexed/searchable columns
        """
        if settings:
            cfg = (settings.dataset_display_fields or {}).get(dataset_id)
            if cfg:
                return list(cfg)
        if ds_info:
            dc = ds_info.get("display_columns") or []
            if dc:
                return list(dc)
            return list(ds_info.get("indexed_columns") or [])
        return []

    async def _dataset_search_cost(self, dataset_id: str, ds_info: Optional[Dict[str, Any]], settings: Optional[BotSettings]) -> int:
        """Search cost = sum of configured coin costs of all DISPLAY fields of the dataset."""
        display_cols = await self._get_display_cols(dataset_id, ds_info, settings)
        if not settings:
            return 0
        return await calculate_query_cost(dataset_id, settings, display_cols)

    def _get_field_aliases(self, dataset_id: str, display_cols: List[str], settings: Optional[BotSettings]) -> Dict[str, str]:
        """Admin alias map for this dataset's visible columns (Title Case default)."""
        return alias_map(dataset_id, display_cols, (settings.dataset_field_aliases or {}) if settings else {})

    # ================= HANDLER REGISTRATION =================

    def _register_handlers(self) -> None:
        if not self.app:
            return

        # /start or /help command
        @self.app.on_message(filters.command(["start", "help"]) & filters.private)
        async def on_start_cmd(client: Client, message: Message):
            user_id = message.from_user.id if message.from_user else 0
            incr_bot_event("messages_received")
            BotStateService.clear_user_selection(user_id)

            # Check if user is banned by admin
            if await self._is_user_admin_banned(user_id):
                lang = BotStateService.get_user_lang(user_id)
                await message.reply_text(t("user_banned", lang=lang))
                return

            # Check if referral code is passed: e.g. /start ref_123456
            inviter_id = None
            pay_order_id = None
            if len(message.command) > 1:
                arg = message.command[1]
                if arg.startswith("ref_"):
                    try:
                        inviter_id = int(arg.replace("ref_", ""))
                    except Exception:
                        pass
                elif arg.startswith("pay_"):
                    # Deep link back from the OxaPay payment page: /start pay_{order_id}
                    pay_order_id = arg.replace("pay_", "", 1).strip()

            first_name = message.from_user.first_name if message.from_user else ""
            username = message.from_user.username if message.from_user else None

            # Check if user already exists in DB
            existing_user = await get_bot_user(user_id)

            if not existing_user:
                # Brand new user: DO NOT write to DB yet!
                # Store in Redis pending captcha solve
                onboarding_data = {
                    "user_id": user_id,
                    "first_name": first_name,
                    "username": username,
                    "inviter_id": inviter_id,
                }
                _store_set(f"bot:pending_onboarding:{user_id}", json.dumps(onboarding_data), ex=86400)

                is_lang_set = _store_get(f"bot:lang_set:{user_id}")
                if not is_lang_set:
                    kb = build_language_keyboard()
                    text = t("choose_lang", lang="fa")
                    await message.reply_text(text, reply_markup=kb)
                    return

                lang = BotStateService.get_user_lang(user_id)
                await self._send_onboarding_captcha(message, user_id, lang)
                return

            # Register or update existing user in DB
            user, is_brand_new = await get_or_create_bot_user(user_id, first_name, username, inviter_id)

            # Check if user has explicitly chosen language
            is_lang_set = _store_get(f"bot:lang_set:{user_id}")
            if not is_lang_set:
                # Ask language first on start
                kb = build_language_keyboard()
                text = t("choose_lang", lang="fa")
                await message.reply_text(text, reply_markup=kb)
                return

            lang = BotStateService.get_user_lang(user_id)

            # Check if user has pending onboarding or pending referral
            if _store_get(f"bot:pending_onboarding:{user_id}") or await has_pending_referral(user_id):
                await self._send_onboarding_captcha(message, user_id, lang)
                return

            # Check forced-join
            passed_fjoin = await self._check_forced_join(user_id, message)
            if not passed_fjoin:
                return

            # Deep link from the payment page: show the payment status view
            if pay_order_id:
                await self._send_payment_status(message, user_id, pay_order_id, lang, edit=False)
                return

            await self._send_main_menu(message, user_id, lang)

        # /wallet command
        @self.app.on_message(filters.command(["wallet", "ref"]) & filters.private)
        async def on_wallet_cmd(client: Client, message: Message):
            user_id = message.from_user.id if message.from_user else 0
            lang = BotStateService.get_user_lang(user_id)
            if await self._is_user_admin_banned(user_id):
                await message.reply_text(t("user_banned", lang=lang))
                return
            await self._send_wallet_view(message, user_id, lang)

        # /redeem, /code, /gift command
        @self.app.on_message(filters.command(["redeem", "code", "gift"]) & filters.private)
        async def on_redeem_cmd(client: Client, message: Message):
            user_id = message.from_user.id if message.from_user else 0
            lang = BotStateService.get_user_lang(user_id)
            if await self._is_user_admin_banned(user_id):
                await message.reply_text(t("user_banned", lang=lang))
                return

            parts = message.text.split(maxsplit=1)
            if len(parts) > 1 and parts[1].strip():
                code_text = parts[1].strip()
                async with AsyncSessionLocal() as db:
                    ok, msg_key, coins = await redeem_gift_code(db, code_text, user_id)
                if ok:
                    incr_bot_event("gift_codes_redeemed")
                    new_balance = await get_user_coins(user_id)
                    kb = InlineKeyboardMarkup([
                        [InlineKeyboardButton(text=t("btn_main_menu", lang), callback_data="nav:main_menu", style=BTN_PRIMARY)]
                    ])
                    await message.reply_text(t("gift_code_success", lang, coins=coins, new_balance=new_balance), reply_markup=kb)
                else:
                    await message.reply_text(t(msg_key, lang))
            else:
                _store_set(f"bot:user_state:{user_id}", "awaiting_gift_code", ex=300)
                kb = InlineKeyboardMarkup([
                    [InlineKeyboardButton(text=t("cancel", lang), callback_data="cancel_gift_code", style=BTN_DANGER)]
                ])
                await message.reply_text(t("prompt_gift_code", lang), reply_markup=kb)

        # Incoming Search Query Text
        @self.app.on_message(filters.text & filters.private & ~filters.command(["start", "help", "wallet", "ref", "redeem", "code", "gift"]))
        async def on_text_message(client: Client, message: Message):
            user_id = message.from_user.id if message.from_user else 0
            lang = BotStateService.get_user_lang(user_id)

            # Check if user is banned by admin
            if await self._is_user_admin_banned(user_id):
                await message.reply_text(t("user_banned", lang=lang))
                return

            # If user has a pending referral or onboarding, require onboarding captcha first!
            if _store_get(f"bot:pending_onboarding:{user_id}") or await has_pending_referral(user_id):
                await self._send_onboarding_captcha(message, user_id, lang)
                return

            # Check if user was prompted to send a gift code
            if _store_get(f"bot:user_state:{user_id}") == "awaiting_gift_code":
                _store_del(f"bot:user_state:{user_id}")
                code_text = (message.text or "").strip()
                async with AsyncSessionLocal() as db:
                    ok, msg_key, coins = await redeem_gift_code(db, code_text, user_id)
                if ok:
                    new_balance = await get_user_coins(user_id)
                    kb = InlineKeyboardMarkup([
                        [InlineKeyboardButton(text=t("btn_main_menu", lang), callback_data="nav:main_menu", style=BTN_PRIMARY)]
                    ])
                    await message.reply_text(t("gift_code_success", lang, coins=coins, new_balance=new_balance), reply_markup=kb)
                else:
                    kb = InlineKeyboardMarkup([
                        [InlineKeyboardButton(text=t("btn_gift_code", lang), callback_data="nav:gift_code", style=BTN_PRIMARY)],
                        [InlineKeyboardButton(text=t("btn_main_menu", lang), callback_data="nav:main_menu", style=BTN_DEFAULT)],
                    ])
                    await message.reply_text(t(msg_key, lang), reply_markup=kb)
                return

            # 1. Check if user is currently banned from captcha failures
            is_banned, remaining_sec = BotStateService.is_user_banned(user_id)
            if is_banned:
                dur_str = format_duration(remaining_sec, lang=lang)
                await message.reply_text(t("captcha_banned", lang=lang, duration=dur_str))
                return

            # 2. Check forced-join
            passed_fjoin = await self._check_forced_join(user_id, message)
            if not passed_fjoin:
                return

            # 3. Check active user selection (dataset & field)
            selection = BotStateService.get_user_selection(user_id)
            dataset_id = selection.get("dataset_id")
            field = selection.get("field")

            if not dataset_id:
                # Prompt user to choose dataset first
                await self._send_datasets_view(message, user_id, lang)
                return

            if not field:
                # Dataset chosen but no field selected yet — ask for field
                datasets = await self.get_allowed_datasets()
                selected_ds = next((d for d in datasets if d["dataset_id"] == dataset_id), None)
                fields = selected_ds.get("indexed_columns", []) if selected_ds else []
                kb = build_fields_keyboard(dataset_id, fields, lang=lang)
                await message.reply_text(t("dataset_info", lang=lang, name=selected_ds.get("display_name", dataset_id) if selected_ds else dataset_id, rows=f"{(selected_ds or {}).get('total_rows', 0):,}", coins=await get_user_coins(user_id), cost=0), reply_markup=kb)
                return

            is_valid, clean_query, err_key = validate_search_query(message.text or "", field=field)
            if not is_valid:
                await message.reply_text(t(err_key or "query_too_short", lang=lang))
                return
            query = clean_query

            # 4. Check user coin balance before captcha (cost = sum of display field costs)
            user_coins = await get_user_coins(user_id)
            settings = await self.get_settings()
            datasets = await self.get_allowed_datasets()
            selected_ds = next((d for d in datasets if d["dataset_id"] == dataset_id), None)
            cost = await self._dataset_search_cost(dataset_id, selected_ds, settings)

            if user_coins < cost:
                await message.reply_text(t("insufficient_coins", lang=lang, coins=user_coins, cost=cost))
                return

            # 5. Create Anti-Bot Visual Captcha session
            incr_bot_event("captcha_challenges")
            targets, all_12 = generate_captcha_data()
            session_token = BotStateService.create_captcha_session(
                user_id=user_id,
                targets=targets,
                all_12=all_12,
                dataset_id=dataset_id,
                field=field,
                query=query,
                action="search",
            )

            # 6. Render captcha image
            try:
                img_bytes = render_captcha_image(targets)
                photo = io.BytesIO(img_bytes)
                photo.name = "captcha.png"
            except Exception as e:
                logger.error(f"Captcha rendering error: {e}")
                photo = None

            caption = (
                f"**{t('captcha_title', lang=lang)}**\n"
                f"{t('captcha_desc', lang=lang)}\n\n"
                f"{t('captcha_progress', lang=lang, count=0)}"
            )

            session = BotStateService.get_captcha_session(session_token)
            nonce = session.get("nonce", "") if session else ""
            kb = build_captcha_keyboard(session_token, all_12, [], nonce, lang=lang)

            if photo:
                await message.reply_photo(photo=photo, caption=caption, reply_markup=kb)
            else:
                await message.reply_text(caption, reply_markup=kb)

        # Callback queries (Buttons)
        @self.app.on_callback_query()
        async def on_callback(client: Client, cq: CallbackQuery):
            user_id = cq.from_user.id if cq.from_user else 0
            data = cq.data or ""
            lang = BotStateService.get_user_lang(user_id)

            if data == "noop":
                await cq.answer()
                return

            # Check if user is banned by admin
            if await self._is_user_admin_banned(user_id):
                await cq.answer(_clean_alert_text(t("user_banned", lang=lang)), show_alert=True)
                return

            # If user has a pending referral or onboarding, block other navigation until captcha & fjoin are complete
            if not data.startswith("cap:") and not data.startswith("cap_cancel:") and not data.startswith("set_lang:") and not data.startswith("fjoin:"):
                if _store_get(f"bot:pending_onboarding:{user_id}") or await has_pending_referral(user_id):
                    await cq.answer(_clean_alert_text(t("captcha_desc", lang=lang)), show_alert=True)
                    return

            # Gift code entry prompt
            if data == "nav:gift_code":
                await cq.answer()
                _store_set(f"bot:user_state:{user_id}", "awaiting_gift_code", ex=300)
                kb = InlineKeyboardMarkup([
                    [InlineKeyboardButton(text=t("cancel", lang), callback_data="cancel_gift_code", style=BTN_DANGER)]
                ])
                await cq.message.edit_text(t("prompt_gift_code", lang), reply_markup=kb)
                return

            # Cancel gift code entry
            if data == "cancel_gift_code":
                _store_del(f"bot:user_state:{user_id}")
                await cq.answer()
                await self._send_main_menu(cq.message, user_id, lang, edit=True)
                return

            # Initial language selection: set_lang:fa or set_lang:en
            if data.startswith("set_lang:"):
                chosen_lang = data.split(":")[1]
                BotStateService.set_user_lang(user_id, chosen_lang)
                _store_set(f"bot:lang_set:{user_id}", "1", ex=30 * 86400)
                await cq.answer()

                # If user has pending onboarding or pending referral, require onboarding captcha first!
                if _store_get(f"bot:pending_onboarding:{user_id}") or await has_pending_referral(user_id):
                    await self._send_onboarding_captcha(cq, user_id, chosen_lang)
                    return

                # Check forced-join after language chosen
                passed_fjoin = await self._check_forced_join(user_id, cq)
                if not passed_fjoin:
                    return

                await self._send_main_menu(cq.message, user_id, chosen_lang, edit=True)
                return

            # Language toggle
            if data == "lang:toggle":
                new_lang = "en" if lang == "fa" else "fa"
                BotStateService.set_user_lang(user_id, new_lang)
                _store_set(f"bot:lang_set:{user_id}", "1", ex=30 * 86400)
                await cq.answer()
                await self._send_main_menu(cq.message, user_id, new_lang, edit=True)
                return

            # Forced Join check button
            if data == "fjoin:check":
                passed = await self._check_forced_join(user_id, cq, send_prompt=False)
                if not passed:
                    await cq.answer(_clean_alert_text(t("forced_join_not_completed", lang=lang)), show_alert=True)
                    return
                await cq.answer(_clean_alert_text(t("forced_join_verified", lang=lang)))
                # Check pending referral reward
                await self._check_and_award_referral(user_id)
                await self._send_main_menu(cq.message, user_id, lang, edit=True)
                return

            # Wallet view button
            if data == "nav:wallet":
                await cq.answer()
                await self._send_wallet_view(cq.message, user_id, lang, edit=True)
                return

            # ===== PAYMENTS: coin purchase flow =====

            # Coin packages picker
            if data == "nav:buy":
                await cq.answer()
                await self._send_packages_view(cq.message, user_id, lang, edit=True)
                return

            # Packages pagination: buy_p:{page}
            if data.startswith("buy_p:"):
                try:
                    page = int(data.split(":")[1])
                except Exception:
                    page = 1
                await self._send_packages_view(cq.message, user_id, lang, edit=True, page=page)
                await cq.answer()
                return

            # Package selected: buy:{package_id}
            if data.startswith("buy:"):
                try:
                    package_id = int(data.split(":")[1])
                except Exception:
                    await cq.answer()
                    return
                await self._handle_buy_package(cq, user_id, package_id, lang)
                return

            # Cancel a pending purchase: buy_cancel:{tx_id}
            if data.startswith("buy_cancel:"):
                try:
                    tx_id = int(data.split(":")[1])
                except Exception:
                    await cq.answer()
                    return
                async with AsyncSessionLocal() as db:
                    tx = await get_transaction(db, tx_id)
                    if not tx or tx.user_id != user_id:
                        await cq.answer("Order not found.", show_alert=True)
                        return
                    ok = await cancel_transaction(db, tx, admin_user_id=None)
                await cq.answer(
                    _clean_alert_text(t("buy_canceled", lang=lang)) if ok
                    else _clean_alert_text(t("buy_cancel_failed", lang=lang)),
                    show_alert=not ok,
                )
                if ok:
                    await self._send_packages_view(cq.message, user_id, lang, edit=True)
                return

            # Payment history: nav:pay_history
            if data == "nav:pay_history":
                await cq.answer()
                await self._send_payment_history(cq.message, user_id, lang, edit=True)
                return

            # Re-check a payment status: pay_check:{order_id}
            if data.startswith("pay_check:"):
                order_id = data.split(":", 1)[1]
                await cq.answer()
                await self._handle_payment_check(cq, user_id, order_id, lang)
                return

            # Datasets pagination: ds_p:{page}
            if data.startswith("ds_p:"):
                page = int(data.split(":")[1])
                await self._send_datasets_view(cq.message, user_id, lang, edit=True, page=page)
                await cq.answer()
                return

            # Navigation: back to datasets list
            if data == "nav:datasets":
                BotStateService.clear_user_selection(user_id)
                await self._send_datasets_view(cq.message, user_id, lang, edit=True, page=1)
                await cq.answer()
                return

            # Navigation: back to compact start menu
            if data == "nav:main_menu":
                BotStateService.clear_user_selection(user_id)
                await self._send_main_menu(cq.message, user_id, lang, edit=True)
                await cq.answer()
                return

            # Dataset selected: ds:{dataset_id}
            if data.startswith("ds:"):
                dataset_id = data.split(":")[1]
                datasets = await self.get_allowed_datasets()
                selected_ds = next((d for d in datasets if d["dataset_id"] == dataset_id), None)
                if not selected_ds:
                    await cq.answer(_clean_alert_text(t("search_disabled", lang=lang)), show_alert=True)
                    return

                BotStateService.set_user_selection(user_id, dataset_id=dataset_id, field=None)
                settings = await self.get_settings()
                fields = selected_ds.get("indexed_columns", [])

                all_cost = await self._dataset_search_cost(dataset_id, selected_ds, settings)
                user_coins = await get_user_coins(user_id)

                text = t(
                    "dataset_info",
                    lang=lang,
                    name=selected_ds.get("display_name", dataset_id),
                    rows=f"{selected_ds.get('total_rows', 0):,}",
                    coins=user_coins,
                    cost=all_cost,
                )
                kb = build_fields_keyboard(dataset_id, fields, lang=lang)
                try:
                    await cq.message.edit_text(text, reply_markup=kb)
                except Exception:
                    pass
                await cq.answer()
                return

            # Field navigation re-select: nav:field_select:{dataset_id}
            if data.startswith("nav:field_select:"):
                dataset_id = data.split(":")[2]
                datasets = await self.get_allowed_datasets()
                selected_ds = next((d for d in datasets if d["dataset_id"] == dataset_id), None)
                if not selected_ds:
                    await cq.answer()
                    return

                settings = await self.get_settings()
                fields = selected_ds.get("indexed_columns", [])
                all_cost = await self._dataset_search_cost(dataset_id, selected_ds, settings)
                user_coins = await get_user_coins(user_id)

                text = t(
                    "dataset_info",
                    lang=lang,
                    name=selected_ds.get("display_name", dataset_id),
                    rows=f"{selected_ds.get('total_rows', 0):,}",
                    coins=user_coins,
                    cost=all_cost,
                )
                kb = build_fields_keyboard(dataset_id, fields, lang=lang)
                try:
                    await cq.message.edit_text(text, reply_markup=kb)
                except Exception:
                    pass
                await cq.answer()
                return

            # Field chosen: fld:{dataset_id}:{field}
            if data.startswith("fld:"):
                parts = data.split(":")
                dataset_id = parts[1]
                field = parts[2]

                datasets = await self.get_allowed_datasets()
                selected_ds = next((d for d in datasets if d["dataset_id"] == dataset_id), None)
                settings = await self.get_settings()
                cost = await self._dataset_search_cost(dataset_id, selected_ds, settings)
                user_coins = await get_user_coins(user_id)

                if user_coins < cost:
                    await cq.answer(
                        _clean_alert_text(t("insufficient_coins", lang=lang, coins=user_coins, cost=cost)),
                        show_alert=True,
                    )
                    return

                BotStateService.set_user_selection(user_id, dataset_id=dataset_id, field=field)

                text = t("enter_query", lang=lang, field=field, cost=cost, coins=user_coins)
                kb = build_query_input_keyboard(dataset_id, lang=lang)
                try:
                    await cq.message.edit_text(text, reply_markup=kb)
                except Exception:
                    pass
                await cq.answer()
                return

            # Cancel Captcha: cap_cancel:{token}
            if data.startswith("cap_cancel:"):
                token = data.split(":")[1]
                BotStateService.delete_captcha_session(token)
                try:
                    await cq.message.delete()
                except Exception:
                    pass
                await cq.answer(t("cancel", lang=lang))
                return

            # Captcha button clicked: cap:{token}:{idx}:{nonce}
            if data.startswith("cap:"):
                await self._handle_captcha_click(cq, data, user_id, lang)
                return

            # Results pagination: res_p:{page}
            if data.startswith("res_p:"):
                page = int(data.split(":")[1])
                await self._handle_results_page(cq, user_id, page, lang)
                return

            # Retry protected result delivery: secure:retry:{dataset_id}:{field}:{page}
            if data.startswith("secure:retry:"):
                parts = data.split(":")
                # parts = ["secure", "retry", dataset_id, field, page] (field may be None string)
                dataset_id = parts[2]
                field = parts[3] if len(parts) > 4 else None
                page = int(parts[4]) if len(parts) > 4 else int(parts[-1])
                await cq.answer()

                raw_payload = _store_get(f"bot:secure_payload:{user_id}")
                if not raw_payload:
                    await cq.message.edit_text(t("no_results", lang=lang, query=""))
                    return

                settings = await self.get_settings()
                token = (settings.result_bot_token or "").strip()
                endpoint = settings.result_bot_api_endpoint or "https://api.telegram.org"
                bot_username = settings.result_bot_username or ""

                ok, err, _ = await send_protected_result(token, user_id, raw_payload, endpoint)
                if ok:
                    summary = t("secure_results_sent", lang=lang, bot=f"@{bot_username}" if bot_username else "")
                    last_raw = _store_get(f"bot:last_search:{user_id}")
                    try:
                        last = json.loads(last_raw) if last_raw else {}
                    except Exception:
                        last = {}
                    kb = build_results_keyboard(
                        last.get("dataset_id", dataset_id),
                        last.get("field", field),
                        page,
                        last.get("total_pages", 1),
                        lang=lang,
                    )
                    try:
                        await cq.message.edit_text(summary, reply_markup=kb)
                    except Exception:
                        pass
                else:
                    await cq.answer(_clean_alert_text(t("secure_results_failed", lang=lang)), show_alert=True)
                return

    # ================= HELPER SENDS =================

    async def _send_main_menu(self, message: Message, user_id: int, lang: str, edit: bool = False):
        """Sends compact start menu (no dataset list) with coin balance + nav buttons."""
        datasets = await self.get_allowed_datasets()
        total_rows = sum(d.get("total_rows", 0) for d in datasets)
        user_coins = await get_user_coins(user_id)

        text = t(
            "welcome",
            lang=lang,
            total_rows=f"{total_rows:,}",
            dataset_count=len(datasets),
            coins=user_coins,
        )
        kb = build_start_menu_keyboard(lang=lang)

        if edit:
            try:
                await message.edit_text(text, reply_markup=kb)
                return
            except Exception:
                pass
        await message.reply_text(text, reply_markup=kb)

    async def _send_datasets_view(self, message: Message, user_id: int, lang: str, edit: bool = False, page: int = 1):
        """Sends the paginated datasets selection list."""
        datasets = await self.get_allowed_datasets(user_id=user_id)
        user_coins = await get_user_coins(user_id)

        balance_label = "موجودی" if lang == "fa" else "Balance"
        text = f"{t('select_dataset', lang=lang)}\n\n{balance_label}: **{user_coins}**"
        kb = build_datasets_keyboard(datasets, lang=lang, page=page)

        if edit:
            try:
                await message.edit_text(text, reply_markup=kb)
                return
            except Exception:
                pass
        await message.reply_text(text, reply_markup=kb)

    async def _send_wallet_view(self, message: Message, user_id: int, lang: str, edit: bool = False):
        """Displays user's wallet balance, coins spent, referral count, and personal referral link."""
        user_coins = await get_user_coins(user_id)

        async with AsyncSessionLocal() as db:
            res = await db.execute(select(BotUser).where(BotUser.user_id == user_id))
            u = res.scalar_one_or_none()
            spent = u.total_spent_coins if u else 0
            ref_count = u.referral_count if u else 0

        settings = await self.get_settings()
        reward = settings.referral_reward_coins if settings else 10
        bot_username = self.bot_info.get("username", "bot") if self.bot_info else "bot"
        ref_link = f"https://t.me/{bot_username}?start=ref_{user_id}"

        text = t(
            "wallet_info",
            lang=lang,
            coins=user_coins,
            spent=spent,
            ref_count=ref_count,
            ref_link=ref_link,
            reward=reward,
        )
        kb = build_wallet_keyboard(lang=lang)

        if edit:
            try:
                await message.edit_text(text, reply_markup=kb)
                return
            except Exception:
                pass
        await message.reply_text(text, reply_markup=kb)

    # ================= PAYMENTS: COIN PURCHASE =================

    async def _send_packages_view(self, message: Message, user_id: int, lang: str, edit: bool = False, page: int = 1):
        """Shows the active coin packages a user can buy via OxaPay."""
        user_coins = await get_user_coins(user_id)

        async with AsyncSessionLocal() as db:
            packages = await list_active_packages(db)

        if not packages:
            text = t("buy_unavailable", lang=lang)
            kb = InlineKeyboardMarkup([
                [InlineKeyboardButton(text=t("btn_main_menu", lang), callback_data="nav:main_menu", style=BTN_DANGER)]
            ])
        else:
            text = t("buy_title", lang=lang, coins=user_coins)
            pkg_dicts = [
                {
                    "id": p.id,
                    "name": p.name,
                    "coins": p.coins,
                    "price": p.price,
                    "currency": p.currency,
                }
                for p in packages
            ]
            kb = build_packages_keyboard(pkg_dicts, lang=lang, page=page)

        if edit:
            try:
                await message.edit_text(text, reply_markup=kb)
                return
            except Exception:
                pass
        await message.reply_text(text, reply_markup=kb)

    async def _handle_buy_package(self, cq: CallbackQuery, user_id: int, package_id: int, lang: str) -> None:
        """Creates an OxaPay invoice for the selected package and shows the pay link."""
        async with AsyncSessionLocal() as db:
            packages = await list_active_packages(db)
            pkg = next((p for p in packages if p.id == package_id), None)
            if not pkg:
                await cq.answer(_clean_alert_text(t("buy_unavailable", lang=lang)), show_alert=True)
                return

            bot_username = (self.bot_info or {}).get("username") if isinstance(self.bot_info, dict) else None
            tx, err = await create_package_invoice(db, user_id, pkg, bot_username=bot_username)

        if err or not tx:
            # i18n keys vs. raw gateway error messages
            if err in ("payments_disabled", "payments_not_configured"):
                alert = t(err, lang=lang)
            else:
                alert = t("invoice_error", lang=lang, error=err or "unknown error")
            await cq.answer(_clean_alert_text(alert), show_alert=True)
            return

        incr_bot_event("invoices_created")

        text = t(
            "payment_invoice_created",
            lang=lang,
            name=tx.package_name,
            coins=tx.coins,
            amount=tx.amount,
            currency=tx.currency,
        )
        kb = build_package_pay_keyboard(tx.id, tx.payment_url or "https://oxapay.com", lang=lang)
        try:
            await cq.message.edit_text(text, reply_markup=kb)
        except Exception:
            pass
        await cq.answer()

    async def _send_payment_history(self, message: Message, user_id: int, lang: str, edit: bool = False):
        """Shows the user's own payment log (last 10 purchases)."""
        async with AsyncSessionLocal() as db:
            txs = await list_user_transactions(db, user_id, limit=10)

        if not txs:
            text = t("pay_history_empty", lang=lang)
        else:
            lines = []
            for tx in txs:
                emoji, label = payment_status_display(tx.status, lang)
                date_str = tx.created_at.strftime("%Y-%m-%d %H:%M") if tx.created_at else "—"
                lines.append(
                    t(
                        "pay_history_item",
                        lang=lang,
                        date=date_str,
                        status_emoji=emoji,
                        status_label=label,
                        package_name=tx.package_name,
                        coins=tx.coins,
                        amount=tx.amount,
                        currency=tx.currency,
                    )
                )
            text = t("pay_history_title", lang=lang, history="\n\n".join(lines))

        kb = build_payment_history_keyboard(lang=lang)
        if edit:
            try:
                await message.edit_text(text, reply_markup=kb)
                return
            except Exception:
                pass
        await message.reply_text(text, reply_markup=kb)

    async def _send_payment_status(self, message: Message, user_id: int, order_id: str, lang: str, edit: bool = True):
        """Renders the status view of one of the user's own payments."""
        async with AsyncSessionLocal() as db:
            tx = await get_transaction_by_order_id(db, order_id)

        if not tx or tx.user_id != user_id:
            await message.reply_text(t("pay_history_empty", lang=lang))
            return

        emoji, label = payment_status_display(tx.status, lang)
        date_str = tx.created_at.strftime("%Y-%m-%d %H:%M") if tx.created_at else "—"
        text = t(
            "payment_status_view",
            lang=lang,
            package=tx.package_name,
            amount=tx.amount,
            currency=tx.currency,
            status_emoji=emoji,
            status_label=label,
            date=date_str,
        )
        kb = build_payment_status_keyboard(tx.order_id, lang=lang)

        if edit:
            try:
                await message.edit_text(text, reply_markup=kb)
                return
            except Exception:
                pass
        await message.reply_text(text, reply_markup=kb)

    async def _handle_payment_check(self, cq: CallbackQuery, user_id: int, order_id: str, lang: str) -> None:
        """Pulls the authoritative status from OxaPay and credits coins if paid."""
        async with AsyncSessionLocal() as db:
            tx = await get_transaction_by_order_id(db, order_id)
            if not tx or tx.user_id != user_id:
                await cq.answer("Order not found.", show_alert=True)
                return
            if not tx.track_id:
                await self._send_payment_status(cq.message, user_id, order_id, lang, edit=True)
                return
            result = await resync_transaction(db, tx)

        if not result.get("ok"):
            await cq.answer(_clean_alert_text(t("pay_check_failed", lang=lang)), show_alert=True)
            return

        granted = (result.get("result") or {}).get("granted")
        await self._send_payment_status(cq.message, user_id, order_id, lang, edit=True)
        if granted:
            await cq.answer(_clean_alert_text(t("payment_success_alert", lang=lang)), show_alert=True)
        else:
            await cq.answer()

    # ================= CAPTCHA CLICK LOGIC =================

    async def _handle_captcha_click(
        self, cq: CallbackQuery, data: str, user_id: int, lang: str
    ) -> None:
        """
        Processes captcha emoji clicks.
        Shuffles button layout on every click.
        Handles penalty escalation (5m -> 10m -> 30m -> 1h -> 12h -> 24h) after 3 failures.
        """
        is_banned, remaining_sec = BotStateService.is_user_banned(user_id)
        if is_banned:
            dur_str = format_duration(remaining_sec, lang=lang)
            await cq.answer(_clean_alert_text(t("captcha_banned", lang=lang, duration=dur_str)), show_alert=True)
            return

        parts = data.split(":")
        session_token = parts[1]
        idx = int(parts[2])
        clicked_nonce = parts[3] if len(parts) > 3 else ""

        session = BotStateService.get_captcha_session(session_token)
        if not session:
            await cq.answer("Captcha expired.", show_alert=True)
            try:
                await cq.message.delete()
            except Exception:
                pass
            if _store_get(f"bot:pending_onboarding:{user_id}") or await has_pending_referral(user_id):
                await self._send_onboarding_captcha(cq, user_id, lang)
            return

        # The captcha session belongs to the user it was issued to — reject
        # clicks from anyone else (shared-group click hijack / replay).
        if int(session.get("user_id", 0)) != int(user_id):
            incr_bot_event("captcha_failures")
            await cq.answer("This challenge is not yours.", show_alert=True)
            return

        if session.get("nonce") != clicked_nonce:
            await cq.answer("Layout refreshed.", show_alert=False)
            return

        all_12 = session.get("all_12", [])
        targets = set(session.get("targets", []))
        selected = list(session.get("selected", []))

        if idx >= len(all_12):
            await cq.answer()
            return

        clicked_emoji = all_12[idx]

        # 1. WRONG EMOJI CLICKED
        if clicked_emoji not in targets:
            incr_bot_event("captcha_failures")
            is_now_banned, fail_count, ban_duration = BotStateService.record_captcha_failure(user_id)
            BotStateService.delete_captcha_session(session_token)

            if is_now_banned:
                dur_str = format_duration(ban_duration, lang=lang)
                ban_text = t("captcha_banned", lang=lang, duration=dur_str)
                await cq.answer(_clean_alert_text(ban_text), show_alert=True)
                try:
                    await cq.message.edit_caption(ban_text)
                except Exception:
                    try:
                        await cq.message.edit_text(ban_text)
                    except Exception:
                        pass
            else:
                wrong_msg = t("captcha_wrong", lang=lang, fails=fail_count)
                await cq.answer(_clean_alert_text(wrong_msg), show_alert=True)
                action = session.get("action", "search" if session.get("dataset_id") else "onboarding")
                try:
                    await cq.message.delete()
                except Exception:
                    pass
                if action == "onboarding":
                    await self._send_onboarding_captcha(cq, user_id, lang)
                else:
                    await self._send_search_captcha(
                        user_id=user_id,
                        dataset_id=session.get("dataset_id"),
                        field=session.get("field"),
                        query=session.get("query"),
                        lang=lang,
                    )
            return

        # 2. ALREADY SELECTED EMOJI
        if clicked_emoji in selected:
            await cq.answer("Already selected!", show_alert=False)
            return

        # 3. CORRECT EMOJI CLICKED
        selected.append(clicked_emoji)
        session["selected"] = selected
        await cq.answer("✓")

        # DID USER SELECT ALL 6 TARGETS?
        if len(selected) >= len(targets):
            # SUCCESS!
            BotStateService.reset_user_penalties(user_id)
            BotStateService.delete_captcha_session(session_token)

            try:
                await cq.message.delete()
            except Exception:
                pass

            action = session.get("action", "search" if session.get("dataset_id") else "onboarding")
            if action == "onboarding":
                # Save user and referral to PostgreSQL main database ONLY AFTER solving captcha!
                pending_raw = _store_get(f"bot:pending_onboarding:{user_id}")
                if pending_raw:
                    try:
                        p_data = json.loads(pending_raw)
                        await get_or_create_bot_user(
                            user_id=user_id,
                            first_name=p_data.get("first_name", ""),
                            username=p_data.get("username"),
                            inviter_id=p_data.get("inviter_id"),
                        )
                    except Exception as e:
                        logger.error(f"Error creating bot user from pending onboarding: {e}")
                    _store_del(f"bot:pending_onboarding:{user_id}")
                else:
                    await get_or_create_bot_user(user_id)

                # Check forced-join next
                passed_fjoin = await self._check_forced_join(user_id, cq)
                if not passed_fjoin:
                    return

                # If forced join also passed, award referral and send main menu!
                await self._check_and_award_referral(user_id)
                await self._send_main_menu(cq.message, user_id, lang)
                return

            wait_msg = await self.app.send_message(chat_id=user_id, text=t("searching", lang=lang))
            await self._execute_search_and_reply(
                message=wait_msg,
                user_id=user_id,
                dataset_id=session["dataset_id"],
                field=session["field"],
                query=session["query"],
                page=1,
                lang=lang,
            )

            # Check if brand new user has a pending referral to award
            await self._check_and_award_referral(user_id)
            return

        # NOT YET FINISHED: Re-shuffle entire 12-button layout & update progress
        BotStateService.update_captcha_session(session_token, session)
        new_nonce = session.get("nonce", "")

        caption = (
            f"**{t('captcha_title', lang=lang)}**\n"
            f"{t('captcha_desc', lang=lang)}\n\n"
            f"{t('captcha_progress', lang=lang, count=len(selected))}"
        )
        kb = build_captcha_keyboard(session_token, all_12, selected, new_nonce, lang=lang)

        try:
            await cq.message.edit_caption(caption=caption, reply_markup=kb)
        except Exception:
            try:
                await cq.message.edit_reply_markup(reply_markup=kb)
            except Exception:
                pass

    # ================= SEARCH EXECUTION & COIN DEDUCTION =================

    @staticmethod
    def _md_to_html(text: str) -> str:
        """Convert bot markdown-ish text (**bold**, `code`) to Telegram Bot API HTML."""
        import re as _re
        text = _re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
        text = _re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
        return text

    @staticmethod
    def _escape_html(text: str) -> str:
        return (
            str(text)
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )

    def _format_results_html(
        self,
        ds_title: str,
        query: str,
        total_count: int,
        took_ms: float,
        page: int,
        total_pages: int,
        records: List[Dict[str, Any]],
        cost: int,
        coins: int,
        lang: str,
        aliases: Optional[Dict[str, str]] = None,
    ) -> str:
        """HTML-formatted results for the protected Result Display Bot (parse_mode=HTML)."""
        header = self._md_to_html(
            t(
                "results_header",
                lang=lang,
                dataset=self._escape_html(ds_title),
                query=self._escape_html(query),
                took=f"{took_ms:.1f}",
                total=f"{total_count:,}",
                page=page,
                total_pages=total_pages,
                cost=cost,
                coins=coins,
            )
        )
        lines = [header, ""]
        for i, rec in enumerate(records):
            item_num = (page - 1) * 5 + i + 1
            lines.append(f"<b>[{item_num}]</b>")
            for k, v in rec.items():
                if v is None or v == "":
                    continue
                val = self._escape_html(v)
                if len(val) > 80:
                    val = val[:77] + "..."
                label = (aliases or {}).get(k) or k
                lines.append(f"• <b>{self._escape_html(label)}</b>: <code>{val}</code>")
            lines.append("")
        return "\n".join(lines).strip()

    async def _deliver_protected_results(
        self,
        message: Message,
        user_id: int,
        settings: BotSettings,
        html_results: str,
        dataset_id: str,
        field: str,
        page: int,
        total_pages: int,
        lang: str,
    ) -> bool:
        """
        Send search results through the dedicated Result Display Bot with
        protect_content=True (no forward, no copy). Falls back gracefully.
        Returns True if delivered successfully.
        """
        token = (settings.result_bot_token or "").strip()
        endpoint = settings.result_bot_api_endpoint or "https://api.telegram.org"
        bot_username = settings.result_bot_username or ""

        # Cache the protected payload so the user can retry delivery
        _store_set(f"bot:secure_payload:{user_id}", html_results, ex=1800)

        ok, err, _ = await send_protected_result(token, user_id, html_results, endpoint)

        kb = build_results_keyboard(dataset_id, field, page, total_pages, lang=lang)

        if ok:
            summary = t("secure_results_sent", lang=lang, bot=f"@{bot_username}" if bot_username else "")
            await message.edit_text(summary, reply_markup=kb)
            return True

        logger.warning(f"Protected result delivery failed for user {user_id}: {err}")
        # Likely cause: user has not started the result bot yet
        fail_text = t("secure_results_failed", lang=lang)
        kb_retry = InlineKeyboardMarkup(
            kb.inline_keyboard
            + [[InlineKeyboardButton(text=t("btn_open_result_bot", lang), url=f"https://t.me/{bot_username}" if bot_username else "https://t.me")]]
            + [[InlineKeyboardButton(text=t("btn_retry_delivery", lang), callback_data=f"secure:retry:{dataset_id}:{field}:{page}")]]
        )
        try:
            await message.edit_text(fail_text, reply_markup=kb_retry)
        except Exception:
            pass
        return False

    async def _execute_search_and_reply(
        self,
        message: Message,
        user_id: int,
        dataset_id: str,
        field: str,
        query: str,
        page: int,
        lang: str,
    ) -> None:
        """Executes ClickHouse search, deducts coins ONLY if results > 0, and replies."""
        datasets = await self.get_allowed_datasets(user_id=user_id)
        ds_info = next((d for d in datasets if d["dataset_id"] == dataset_id), None)
        if not ds_info:
            await message.edit_text(t("search_disabled", lang=lang))
            return

        table_name = ds_info["clickhouse_table"]
        indexed_cols = ds_info["indexed_columns"]
        settings = await self.get_settings()

        # Visible fields: admin-configured display fields (cost is based on THESE)
        display_cols = await self._get_display_cols(dataset_id, ds_info, settings)
        field_aliases = self._get_field_aliases(dataset_id, display_cols, settings)
        search_field = None if not field or field == "__all__" else field

        cost = await self._dataset_search_cost(dataset_id, ds_info, settings)
        user_coins = await get_user_coins(user_id)

        # Check balance for at least 1 record
        if user_coins < cost:
            await message.edit_text(t("insufficient_coins", lang=lang, coins=user_coins, cost=cost))
            return

        # Calculate how many records (up to configured max) the user can afford right now
        max_batch = getattr(settings, "search_cache_max_records", 15) or 15
        cache_ttl = (getattr(settings, "search_cache_ttl_minutes", 10) or 10) * 60
        affordable_records = min(max_batch, max(1, user_coins // cost)) if cost > 0 else max_batch

        try:
            total_count, records, took_ms = await search_clickhouse_async(
                table_name=table_name,
                indexed_columns=indexed_cols,
                query=query,
                field=search_field,
                match_type="contains",
                projected_columns=display_cols if display_cols else None,
                custom_offset=0,
                custom_limit=affordable_records,
            )
        except Exception as e:
            logger.exception(f"ClickHouse search error: {e}")
            incr_bot_event("search_errors")
            incr_bot_event("bot_errors")
            await message.edit_text(
                t("search_error_generic", lang=lang)
                if t("search_error_generic", lang=lang) != "search_error_generic"
                else "⚠️ Search is temporarily unavailable. Please try again in a few moments."
            )
            return

        # DEDUCT COINS ONLY IF RESULTS > 0 !
        remaining_coins = user_coins
        deducted_cost = 0
        if total_count > 0:
            deducted_cost = cost
            ok_deduct, remaining_coins = await deduct_search_cost(user_id, cost)
            if ok_deduct:
                incr_bot_event("searches_served")
                incr_bot_event("coins_spent", amount=deducted_cost)
        else:
            incr_bot_event("searches_served")
            log_bot_activity(
                user_id=user_id,
                activity_type="coin_deduct",
                details={
                    "amount": deducted_cost,
                    "reason": f"Search in {ds_info.get('display_name', dataset_id)}",
                    "balance_after": remaining_coins,
                },
            )

        # Log search query activity (non-blocking)
        log_bot_activity(
            user_id=user_id,
            activity_type="search",
            details={
                "dataset_id": dataset_id,
                "dataset_title": ds_info.get("display_name", dataset_id),
                "field": field or "all",
                "query": query,
                "total_count": total_count,
                "took_ms": round(took_ms, 1),
                "cost": deducted_cost,
                "balance_after": remaining_coins,
            },
        )

        total_pages = total_count

        # Save search query in user state for pagination (with 10-minute TTL = 600s)
        last_search = {
            "dataset_id": dataset_id,
            "field": field,
            "query": query,
            "total_count": total_count,
            "total_pages": total_pages,
            "cost": cost,
            "records": records,
            "cached_count": len(records),
            "has_more": total_count > len(records),
            "viewed_pages": [1],
            "display_cols": display_cols,
            "aliases": field_aliases,
            "ds_title": ds_info.get("display_name", dataset_id),
            "took_ms": took_ms,
            "max_batch": max_batch,
            "cache_ttl": cache_ttl,
        }
        redis_key = f"bot:last_search:{user_id}"
        _store_set(redis_key, json.dumps(last_search), ex=cache_ttl)

        if total_count == 0 or not records:
            text = t("no_results", lang=lang, query=query)
            kb = build_results_keyboard(dataset_id, field, 1, 1, lang=lang)
            await message.edit_text(text, reply_markup=kb)
            return

        # PROTECTED RESULT DELIVERY via dedicated Result Display Bot (Kurigram obfuscated deep-link)
        if settings and settings.result_bot_enabled and (settings.result_bot_token or "").strip():
            token = generate_result_token(
                user_id=user_id,
                dataset_id=dataset_id,
                field=field,
                query=query,
                page=1,
                total_pages=total_pages,
                total_count=total_count,
                records=records,
                ds_title=ds_info.get("display_name", dataset_id),
                took_ms=took_ms,
                cost=deducted_cost,
                coins=remaining_coins,
                lang=lang,
                display_cols=display_cols,
                aliases=field_aliases,
                has_more=total_count > len(records),
                viewed_pages=[1],
                ttl_sec=cache_ttl,
                max_batch=max_batch,
            )
            bot_username = (settings.result_bot_username or "").strip()
            if not bot_username:
                from app.bot.result_bot_manager import ResultBotManager
                rb_info = ResultBotManager.get_instance().bot_info
                if rb_info and rb_info.get("username"):
                    bot_username = rb_info["username"]
            text = t(
                "results_ready_link",
                lang=lang,
                dataset=ds_info.get("display_name", dataset_id),
                query=query,
                total=f"{total_count:,}",
                took=f"{took_ms:.1f}",
                cost=deducted_cost,
                coins=remaining_coins,
            )
            kb = build_result_link_keyboard(bot_username, token, lang=lang)
            await message.edit_text(text, reply_markup=kb)
            return

        # Fallback: show results directly in the main bot (result bot disabled)
        text = self._format_results_text(
            ds_title=ds_info.get("display_name", dataset_id),
            query=query,
            total_count=total_count,
            took_ms=took_ms,
            page=1,
            total_pages=total_pages,
            records=[records[0]],
            cost=deducted_cost,
            coins=remaining_coins,
            lang=lang,
            aliases=field_aliases,
        )
        kb = build_results_keyboard(dataset_id, field, 1, total_pages, lang=lang)
        await message.edit_text(text, reply_markup=kb)

    async def _handle_results_page(
        self, cq: CallbackQuery, user_id: int, page: int, lang: str
    ) -> None:
        """Paginates through previously executed search results and deducts page cost."""
        redis_key = f"bot:last_search:{user_id}"
        raw = _store_get(redis_key)
        if not raw:
            alert_text = (
                "نشست جستجو منقضی شده است. لطفاً دوباره جستجو کنید."
                if lang == "fa"
                else "Search session expired. Please search again."
            )
            await cq.answer(_clean_alert_text(alert_text), show_alert=True)
            try:
                expired_text = (
                    "⌛ **نشست جستجو منقضی شده است.**\n\n"
                    "مهلت نگهداری نتایج در کش به پایان رسیده است. لطفاً جستجوی جدیدی ثبت کنید."
                    if lang == "fa"
                    else "⌛ **Search session expired.**\n\n"
                    "The cache window has ended. Please submit a new search query."
                )
                kb = InlineKeyboardMarkup([
                    [InlineKeyboardButton(text=t("btn_search_datasets", lang), callback_data="nav:datasets", style=BTN_PRIMARY)],
                    [InlineKeyboardButton(text=t("btn_main_menu", lang), callback_data="nav:main_menu", style=BTN_DANGER)],
                ])
                await cq.message.edit_text(expired_text, reply_markup=kb)
            except Exception as e:
                logger.warning(f"Failed to edit expired search message: {e}")
            return

        try:
            last = json.loads(raw)
        except Exception:
            return

        cost = last.get("cost", 0)
        max_batch = last.get("max_batch", 15) or 15
        cache_ttl = last.get("cache_ttl", 600) or 600
        viewed_pages = last.setdefault("viewed_pages", [1])
        cached_records = last.setdefault("records", [])
        total_count = last.get("total_count", len(cached_records))
        has_more = last.get("has_more", False)

        if page < 1 or (total_count and page > total_count):
            await cq.answer()
            return

        target_idx = page - 1
        if target_idx < len(cached_records):
            # Record is ALREADY in the local cache!
            if cost > 0 and page not in viewed_pages:
                user_coins = await get_user_coins(user_id)
                if user_coins < cost:
                    await cq.answer(_clean_alert_text(t("insufficient_coins", lang=lang, coins=user_coins, cost=cost)), show_alert=True)
                    return
                ok_deduct, remaining_coins = await deduct_search_cost(user_id, cost)
                if not ok_deduct:
                    await cq.answer(_clean_alert_text(t("insufficient_coins", lang=lang, coins=user_coins, cost=cost)), show_alert=True)
                    return
                viewed_pages.append(page)
                last["coins"] = remaining_coins
                _store_set(redis_key, json.dumps(last), ex=cache_ttl)
        else:
            # End of cache reached! Check if more data exists in DB
            if not has_more:
                await cq.answer("رکورد دیگری برای این جستجو وجود ندارد.", show_alert=True)
                return

            user_coins = await get_user_coins(user_id)
            if user_coins < cost:
                await cq.answer(_clean_alert_text(t("insufficient_coins", lang=lang, coins=user_coins, cost=cost)), show_alert=True)
                return

            more_affordable = min(max_batch, max(1, user_coins // cost)) if cost > 0 else max_batch
            new_records = await self._fetch_more_search_records(last, offset=len(cached_records), limit=more_affordable)
            if not new_records:
                last["has_more"] = False
                _store_set(redis_key, json.dumps(last), ex=cache_ttl)
                await cq.answer("رکورد دیگری یافت نشد.", show_alert=True)
                return

            cached_records.extend(new_records)
            last["records"] = cached_records
            last["has_more"] = total_count > len(cached_records)

            ok_deduct, remaining_coins = await deduct_search_cost(user_id, cost)
            if ok_deduct:
                viewed_pages.append(page)
                last["coins"] = remaining_coins

            _store_set(redis_key, json.dumps(last), ex=cache_ttl)

        last["page"] = page
        current_record = [cached_records[target_idx]] if target_idx < len(cached_records) else []

        text = self._format_results_text(
            ds_title=last.get("ds_title", last["dataset_id"]),
            query=last["query"],
            total_count=total_count,
            took_ms=last.get("took_ms", 0),
            page=page,
            total_pages=total_count,
            records=current_record,
            cost=cost,
            coins=await get_user_coins(user_id),
            lang=lang,
            aliases=last.get("aliases"),
        )
        kb = build_results_keyboard(last["dataset_id"], last["field"], page, total_count, lang=lang)
        await cq.answer()
        try:
            await cq.message.edit_text(text, reply_markup=kb)
        except Exception as e:
            logger.warning(f"Failed to edit results page in bot: {e}")
            try:
                await cq.answer(
                    "خطا در به‌روزرسانی پیام." if lang == "fa" else "Error updating message.",
                    show_alert=True
                )
            except Exception:
                pass

    async def _fetch_more_search_records(self, search_data: Dict[str, Any], offset: int, limit: int) -> List[Dict[str, Any]]:
        """Fetch next batch of records from ClickHouse when user reaches the end of the cache."""
        dataset_id = search_data["dataset_id"]
        field = search_data["field"]
        query = search_data["query"]
        display_cols = search_data.get("display_cols")

        try:
            datasets = await self.get_allowed_datasets()
            ds_info = next((d for d in datasets if d["dataset_id"] == dataset_id), None)
            if not ds_info:
                return []

            _total, records, _took = await search_clickhouse_async(
                table_name=ds_info["clickhouse_table"],
                indexed_columns=ds_info.get("indexed_columns") or [],
                query=query,
                field=None if not field or field == "__all__" else field,
                match_type="contains",
                projected_columns=display_cols,
                custom_offset=offset,
                custom_limit=limit,
            )
            return records
        except Exception as e:
            logger.error(f"Error fetching more search records: {e}")
            return []

    def _format_results_text(
        self,
        ds_title: str,
        query: str,
        total_count: int,
        took_ms: float,
        page: int,
        total_pages: int,
        records: List[Dict[str, Any]],
        cost: int,
        coins: int,
        lang: str,
        aliases: Optional[Dict[str, str]] = None,
    ) -> str:
        header = t(
            "results_header",
            lang=lang,
            dataset=ds_title,
            query=query,
            took=f"{took_ms:.1f}",
            total=f"{total_count:,}",
            page=page,
            total_pages=total_pages,
            cost=cost,
            coins=coins,
        )

        lines = [header, ""]

        for rec in records:
            for k, v in rec.items():
                if v is None or v == "":
                    continue
                val_str = str(v).replace("`", "").replace("*", "")
                if len(val_str) > 120:
                    val_str = val_str[:117] + "..."
                label = (aliases or {}).get(k) or k
                lines.append(f"• **{label}**: `{val_str}`")
            lines.append("")

        return "\n".join(lines).strip()

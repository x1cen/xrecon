"""
Result Bot Manager — a separate Kurigram bot that delivers search results
with protect_content=True (no forward / no copy).

Flow:
  1. Main bot generates a result token and sends a deep-link button:
       t.me/{result_bot}?start=view_{token}
  2. User opens result bot → /start view_{token}
  3. Result bot resolves the token from Redis, renders protected message,
     shows inline pagination buttons.
  4. Pagination callbacks: result_page:{token}:{page}
"""
import asyncio
import logging
from typing import Optional, Dict, Any, List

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
from app.db.models import BotSettings
from app.services.result_token_service import resolve_result_token, generate_result_token, update_result_token_payload, delete_result_token
from app.services.clickhouse_service import search_clickhouse_async
from app.bot.service import BotStateService, _store_get, _store_set, _clean_alert_text
from app.bot.i18n import t

logger = logging.getLogger("xrecon.result_bot")

# Button style helpers (Kurigram extended API, falls back gracefully)
try:
    BTN_PRIMARY = enums.ButtonStyle.PRIMARY
    BTN_SUCCESS = enums.ButtonStyle.SUCCESS
    BTN_DANGER = enums.ButtonStyle.DANGER
    BTN_DEFAULT = enums.ButtonStyle.DEFAULT
except Exception:
    BTN_PRIMARY = BTN_SUCCESS = BTN_DANGER = BTN_DEFAULT = None


def _styled_btn(text: str, callback_data: str, style=None) -> InlineKeyboardButton:
    if style is not None:
        try:
            return InlineKeyboardButton(text=text, callback_data=callback_data, style=style)
        except Exception:
            pass
    return InlineKeyboardButton(text=text, callback_data=callback_data)


PAGE_SIZE = 1


def _escape_html(v) -> str:
    return str(v).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _build_result_message(payload: Dict[str, Any]) -> str:
    page = payload.get("page", 1)
    total_pages = payload.get("total_pages", 1)
    total_count = payload.get("total_count", 1)
    ds_title = payload.get("ds_title", "")
    query = payload.get("query", "")
    took_ms = payload.get("took_ms", 0)
    cost = payload.get("cost", 0)
    coins = payload.get("coins", 0)
    records = payload.get("records", [])
    aliases = payload.get("aliases") or {}
    lang = payload.get("lang") or "en"

    header = t(
        "results_header_html",
        lang=lang,
        dataset=_escape_html(ds_title),
        query=_escape_html(query),
        total=f"{total_count:,}",
        took=f"{took_ms:.1f}",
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
            val = _escape_html(v)
            if len(val) > 150:
                val = val[:147] + "..."
            label = aliases.get(k) or k
            lines.append(f"• <b>{_escape_html(label)}</b>: <code>{val}</code>")
        lines.append("")
    return "\n".join(lines).strip()


def _build_pagination_keyboard(token: str, page: int, total_pages: int, lang: str = "en") -> InlineKeyboardMarkup:
    row = []
    if page > 1:
        row.append(_styled_btn(t("prev_page", lang=lang), f"result_page:{token}:{page - 1}", BTN_PRIMARY))
    if total_pages > 1:
        row.append(_styled_btn(f"{page} / {total_pages}", "noop"))
    if page < total_pages:
        row.append(_styled_btn(t("next_page", lang=lang), f"result_page:{token}:{page + 1}", BTN_PRIMARY))
    rows = [row] if row else []
    rows.append([_styled_btn(t("btn_close", lang=lang), f"result_close:{token}", BTN_DANGER)])
    return InlineKeyboardMarkup(rows)


class ResultBotManager:
    _instance: Optional["ResultBotManager"] = None

    def __init__(self):
        self.app: Optional[Client] = None
        self.is_running: bool = False
        self.bot_info: Optional[Dict[str, Any]] = None
        self.last_error: Optional[str] = None
        self._lock = asyncio.Lock()

    @classmethod
    def get_instance(cls) -> "ResultBotManager":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    async def _get_settings(self) -> Optional[BotSettings]:
        try:
            async with AsyncSessionLocal() as db:
                res = await db.execute(select(BotSettings).where(BotSettings.id == 1))
                return res.scalar_one_or_none()
        except Exception as e:
            logger.error(f"ResultBot: error reading settings: {e}")
            return None

    async def start(self) -> bool:
        async with self._lock:
            if self.is_running:
                return True

            settings = await self._get_settings()
            if not settings or not settings.result_bot_enabled:
                logger.info("Result bot is disabled. Skipping start.")
                return False

            token = (settings.result_bot_token or "").strip()
            if not token:
                self.last_error = "Result bot token is empty."
                return False

            api_id = settings.api_id or 2040
            api_hash = settings.api_hash or "b18441a1ff607e10a989891a5462e627"

            try:
                # Persistent on-disk SQLite session per token (NO in_memory, NO session string)
                # Reuses established auth key to eliminate Telegram 420 FLOOD_WAIT
                import os, hashlib
                sessions_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "sessions"))
                os.makedirs(sessions_dir, exist_ok=True)
                token_prefix = token.split(":")[0] if ":" in token else "resbot"
                token_hash = hashlib.sha256(token.encode()).hexdigest()[:8]
                session_name = os.path.join(sessions_dir, f"result_bot_{token_prefix}_{token_hash}")

                self.app = Client(
                    name=session_name,
                    api_id=api_id,
                    api_hash=api_hash,
                    bot_token=token,
                )
                self._register_handlers()
                await self.app.start()
                me = await self.app.get_me()
                self.bot_info = {
                    "id": me.id,
                    "first_name": me.first_name,
                    "username": me.username,
                }
                self.is_running = True
                self.last_error = None
                logger.info(f"Result Bot started as @{me.username}")

                # Sync username back to settings if missing or changed
                try:
                    async with AsyncSessionLocal() as db:
                        res = await db.execute(select(BotSettings).where(BotSettings.id == 1))
                        s = res.scalar_one_or_none()
                        if s and s.result_bot_username != me.username:
                            s.result_bot_username = me.username
                            await db.commit()
                except Exception as db_err:
                    logger.warning(f"Could not update result_bot_username in DB: {db_err}")

                return True
            except Exception as e:
                self.is_running = False
                self.last_error = str(e)
                logger.exception(f"Failed to start Result Bot: {e}")
                return False

    async def stop(self) -> None:
        async with self._lock:
            if self.app and self.is_running:
                try:
                    await self.app.stop()
                except Exception as e:
                    logger.warning(f"Error stopping result bot: {e}")
            self.app = None
            self.is_running = False
            self.bot_info = None

    async def restart(self) -> bool:
        await self.stop()
        return await self.start()

    def get_status(self) -> Dict[str, Any]:
        return {
            "is_running": self.is_running,
            "bot_info": self.bot_info,
            "last_error": self.last_error,
        }

    def _register_handlers(self):
        app = self.app

        @app.on_message(filters.command("start") & filters.private)
        async def handle_start(client: Client, message: Message):
            user_id = message.from_user.id if message.from_user else 0
            logger.info(f"ResultBot received /start from {user_id}: text={message.text}")
            param = ""
            if message.command and len(message.command) > 1:
                param = message.command[1].strip()
            elif message.text:
                parts = message.text.split(maxsplit=1)
                if len(parts) > 1:
                    param = parts[1].strip()

            if param.startswith("view_"):
                token = param[5:]
                logger.info(f"ResultBot delivering result for token: {token[:20]}... to user {user_id}")
                await self._deliver_result(message, token, page=None)
            else:
                user_lang = BotStateService.get_user_lang(user_id) or "en"
                text = (
                    "این ربات صرفاً جهت نمایش نتایج جستجو استفاده می‌شود.\n"
                    "از ربات اصلی جستجو کنید و نتایج اینجا ارسال می‌شوند."
                    if user_lang == "fa"
                    else "This bot is exclusively used to display search results.\n"
                    "Search in the main bot and your results will be delivered here."
                )
                await message.reply_text(text, protect_content=True)

        @app.on_callback_query(filters.regex(r"^result_page:(.+):(\d+)$"))
        async def handle_page(client: Client, cq: CallbackQuery):
            parts = cq.data.split(":")
            # token may contain colons — reconstruct: everything between first and last ":"
            page = int(parts[-1])
            token = ":".join(parts[1:-1])
            await cq.answer()
            await self._paginate_result(cq, token, page)

        @app.on_callback_query(filters.regex(r"^result_close:"))
        async def handle_close(client: Client, cq: CallbackQuery):
            user_id = cq.from_user.id if cq.from_user else 0
            user_lang = BotStateService.get_user_lang(user_id) or "en"
            await cq.answer(t("btn_close", lang=user_lang))
            try:
                await cq.message.delete()
            except Exception:
                pass

    async def _deliver_result(self, message: Message, token: str, page: Optional[int] = None):
        payload = resolve_result_token(token)
        sender_id = message.from_user.id if message.from_user else 0
        user_lang = (payload.get("lang") if payload else None) or BotStateService.get_user_lang(sender_id) or "en"

        if not payload:
            await message.reply_text(
                t("result_token_expired", lang=user_lang),
                protect_content=True,
            )
            return

        # The payload (full search results) belongs to the user who ran the
        # query — refuse anyone who obtained/forwarded the deep link.
        if payload.get("user_id") and int(payload["user_id"]) != int(sender_id):
            logger.warning(
                f"Result token ownership mismatch: issued to {payload.get('user_id')}, "
                f"opened by {sender_id} — refused."
            )
            await message.reply_text(
                t("result_not_yours", lang=user_lang),
                protect_content=True,
            )
            return

        # Show single record for page 1 from cache
        current_record = [payload["records"][0]] if payload.get("records") else []
        display_payload = {**payload, "records": current_record, "page": 1, "lang": user_lang}
        text = _build_result_message(display_payload)
        kb = _build_pagination_keyboard(token, 1, payload.get("total_pages", payload.get("total_count", 1)), lang=user_lang)
        await message.reply_text(text, reply_markup=kb, parse_mode=enums.ParseMode.HTML, protect_content=True)

    async def _paginate_result(self, cq: CallbackQuery, token: str, page: int):
        payload = resolve_result_token(token)
        viewer_id = cq.from_user.id if cq.from_user else 0
        viewer_lang = BotStateService.get_user_lang(viewer_id) or "en"

        if not payload:
            alert_text = t("result_token_expired", lang=viewer_lang)
            await cq.answer(_clean_alert_text(alert_text), show_alert=True)
            try:
                expired_text = (
                    "⌛ <b>این نتایج منقضی شده است.</b>\n\n"
                    "مهلت این نشست به پایان رسیده است. لطفاً در ربات اصلی مجدداً جستجو کنید."
                    if viewer_lang == "fa"
                    else "⌛ <b>This search session has expired.</b>\n\n"
                    "The cache window has ended. Please perform a new search in the main bot."
                )
                kb = InlineKeyboardMarkup([[
                    _styled_btn(t("btn_close", lang=viewer_lang), f"result_close:{token}", BTN_DANGER)
                ]])
                await cq.message.edit_text(expired_text, reply_markup=kb, parse_mode=enums.ParseMode.HTML)
            except Exception as e:
                logger.warning(f"Failed to edit expired result message in ResultBot: {e}")
            return

        user_lang = payload.get("lang") or viewer_lang

        # Ownership guard: only the original querier may paginate the payload.
        if payload.get("user_id") and int(payload["user_id"]) != int(viewer_id):
            logger.warning(
                f"Result pagination ownership mismatch: issued to {payload.get('user_id')}, "
                f"clicked by {viewer_id} — refused."
            )
            await cq.answer(_clean_alert_text(t("result_not_yours", lang=user_lang)), show_alert=True)
            return

        user_id = payload.get("user_id")
        cost = payload.get("cost", 0)
        viewed_pages = payload.setdefault("viewed_pages", [1])
        cached_records = payload.setdefault("records", [])
        total_count = payload.get("total_count", len(cached_records))
        has_more = payload.get("has_more", False)
        max_batch = payload.get("max_batch") or 15

        if page < 1 or (total_count and page > total_count):
            await cq.answer()
            return

        target_idx = page - 1
        if target_idx < len(cached_records):
            # Record is ALREADY in the local cache! Fast response with no ClickHouse query
            if user_id and cost > 0 and page not in viewed_pages:
                from app.services.bot_user_service import get_user_coins, deduct_search_cost
                coins = await get_user_coins(user_id)
                if coins < cost:
                    await cq.answer(_clean_alert_text(t("insufficient_coins_page", lang=user_lang, cost=cost)), show_alert=True)
                    return
                ok_deduct, _rem = await deduct_search_cost(user_id, cost)
                if not ok_deduct:
                    await cq.answer(_clean_alert_text(t("insufficient_coins_page", lang=user_lang, cost=cost)), show_alert=True)
                    return
                viewed_pages.append(page)
                from app.services.redis_service import incr_bot_event
                incr_bot_event("searches_served")
                incr_bot_event("coins_spent", amount=cost)
                payload["coins"] = await get_user_coins(user_id)
                update_result_token_payload(token, payload)
        else:
            # End of cache reached! User wants record beyond cached_records
            if not has_more:
                await cq.answer(_clean_alert_text(t("no_more_records", lang=user_lang)), show_alert=True)
                return

            from app.services.bot_user_service import get_user_coins, deduct_search_cost
            coins = await get_user_coins(user_id)
            if coins < cost:
                await cq.answer(_clean_alert_text(t("insufficient_coins_page", lang=user_lang, cost=cost)), show_alert=True)
                return

            more_affordable = min(max_batch, max(1, coins // cost)) if cost > 0 else max_batch
            new_records = await self._fetch_more_records(payload, offset=len(cached_records), limit=more_affordable)
            if not new_records:
                payload["has_more"] = False
                update_result_token_payload(token, payload)
                await cq.answer(_clean_alert_text(t("no_more_records", lang=user_lang)), show_alert=True)
                return

            cached_records.extend(new_records)
            payload["records"] = cached_records
            payload["has_more"] = total_count > len(cached_records)

            # Deduct cost for this newly accessed page
            ok_deduct, _rem = await deduct_search_cost(user_id, cost)
            if ok_deduct:
                viewed_pages.append(page)
                from app.services.redis_service import incr_bot_event
                incr_bot_event("searches_served")
                incr_bot_event("coins_spent", amount=cost)
                payload["coins"] = await get_user_coins(user_id)

            update_result_token_payload(token, payload)

        payload["page"] = page
        payload["lang"] = user_lang
        current_record = [cached_records[target_idx]] if target_idx < len(cached_records) else []
        display_payload = {**payload, "records": current_record}

        text = _build_result_message(display_payload)
        kb = _build_pagination_keyboard(token, page, total_count, lang=user_lang)
        try:
            await cq.message.edit_text(text, reply_markup=kb, parse_mode=enums.ParseMode.HTML)
        except Exception as e:
            logger.warning(f"edit_text failed in result bot: {e}")
            try:
                await cq.answer(
                    "خطا در به‌روزرسانی پیام." if user_lang == "fa" else "Error updating message.",
                    show_alert=True
                )
            except Exception:
                pass

    async def _fetch_more_records(self, payload: Dict[str, Any], offset: int, limit: int) -> List[Dict[str, Any]]:
        """Fetch next batch of records from ClickHouse when user reaches the end of the cache."""
        from app.db.session import AsyncSessionLocal
        from app.db.models import Dataset
        from app.services.clickhouse_service import search_clickhouse_async

        dataset_id = payload["dataset_id"]
        field = payload["field"]
        query = payload["query"]
        display_cols = payload.get("display_cols") or None

        try:
            async with AsyncSessionLocal() as db:
                res = await db.execute(
                    select(Dataset).where(Dataset.dataset_id == dataset_id, Dataset.status == "ready")
                )
                ds = res.scalar_one_or_none()
            if not ds:
                return []

            _total, records, _took = await search_clickhouse_async(
                table_name=ds.clickhouse_table,
                indexed_columns=ds.indexed_columns or [],
                query=query,
                field=None if not field or field == "__all__" else field,
                match_type="contains",
                projected_columns=display_cols,
                custom_offset=offset,
                custom_limit=limit,
            )
            return records
        except Exception as e:
            logger.error(f"Error fetching more records from ClickHouse: {e}")
            return []

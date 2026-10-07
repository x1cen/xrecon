"""
Inline keyboard builders for XRecon Telegram Bot.
Uses Kurigram's native ButtonStyle (PRIMARY, SUCCESS, DANGER) for colored buttons.
Strictly clean button texts without decorative emojis.
"""
import random
from typing import List, Dict, Any, Optional

try:
    import kurigram as pyrogram
    from kurigram import enums
except ImportError:
    import pyrogram
    from pyrogram import enums

from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from app.bot.i18n import t

# Safe ButtonStyle helpers
BTN_PRIMARY = getattr(enums.ButtonStyle, "PRIMARY", enums.ButtonStyle.DEFAULT)
BTN_SUCCESS = getattr(enums.ButtonStyle, "SUCCESS", enums.ButtonStyle.DEFAULT)
BTN_DANGER = getattr(enums.ButtonStyle, "DANGER", enums.ButtonStyle.DEFAULT)
BTN_DEFAULT = getattr(enums.ButtonStyle, "DEFAULT", None)


def build_language_keyboard() -> InlineKeyboardMarkup:
    """Builds initial language selection keyboard on /start."""
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(text="فارسی (Persian)", callback_data="set_lang:fa", style=BTN_PRIMARY),
            InlineKeyboardButton(text="English", callback_data="set_lang:en", style=BTN_PRIMARY),
        ]
    ])


def build_start_menu_keyboard(lang: str = "fa") -> InlineKeyboardMarkup:
    """Builds the clean initial menu on /start with navigation buttons."""
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                text=t("btn_search_datasets", lang),
                callback_data="nav:datasets",
                style=BTN_PRIMARY,
            )
        ],
        [
            InlineKeyboardButton(
                text=t("btn_buy_coins", lang),
                callback_data="nav:buy",
                style=BTN_SUCCESS,
            ),
        ],
        [
            InlineKeyboardButton(
                text=t("btn_wallet", lang),
                callback_data="nav:wallet",
                style=BTN_SUCCESS,
            ),
            InlineKeyboardButton(
                text=t("btn_gift_code", lang),
                callback_data="nav:gift_code",
                style=BTN_PRIMARY,
            ),
        ],
        [
            InlineKeyboardButton(
                text=t("switch_lang", lang),
                callback_data="lang:toggle",
                style=BTN_DEFAULT,
            )
        ],
    ])


def build_result_link_keyboard(result_bot_username: str, token: str, lang: str = "fa") -> InlineKeyboardMarkup:
    """Button linking directly to the dedicated Kurigram Result Bot with obfuscated view token."""
    url = f"https://t.me/{result_bot_username}?start=view_{token}"
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                text=t("view_results_in_bot", lang),
                url=url,
            )
        ],
        [
            InlineKeyboardButton(
                text=t("btn_main_menu", lang),
                callback_data="nav:main_menu",
                style=BTN_DANGER,
            )
        ],
    ])


def build_datasets_keyboard(
    datasets: List[Dict[str, Any]],
    lang: str = "fa",
    page: int = 1,
    per_page: int = 6,
) -> InlineKeyboardMarkup:
    """Builds clean paginated inline keyboard for choosing datasets (no emojis)."""
    total = len(datasets)
    total_pages = max(1, (total + per_page - 1) // per_page)
    page = max(1, min(page, total_pages))

    start = (page - 1) * per_page
    page_items = datasets[start : start + per_page]

    rows = []
    # 2 datasets per row
    row = []
    for ds in page_items:
        title = ds.get("display_name") or ds.get("dataset_id")
        cb_data = f"ds:{ds.get('dataset_id')}"
        row.append(InlineKeyboardButton(text=title, callback_data=cb_data, style=BTN_DEFAULT))
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)

    # Pagination navigation row if > 1 page
    if total_pages > 1:
        nav_row = []
        if page > 1:
            nav_row.append(InlineKeyboardButton(text="<", callback_data=f"ds_p:{page - 1}", style=BTN_PRIMARY))
        nav_row.append(
            InlineKeyboardButton(
                text=f"{page} / {total_pages}", callback_data="noop"
            )
        )
        if page < total_pages:
            nav_row.append(InlineKeyboardButton(text=">", callback_data=f"ds_p:{page + 1}", style=BTN_PRIMARY))
        rows.append(nav_row)

    # Action row: Wallet & Referral + Back to Main Menu
    rows.append([
        InlineKeyboardButton(text=t("btn_wallet", lang), callback_data="nav:wallet", style=BTN_SUCCESS),
        InlineKeyboardButton(text=t("btn_main_menu", lang), callback_data="nav:main_menu", style=BTN_DANGER),
    ])

    return InlineKeyboardMarkup(rows)


def build_fields_keyboard(
    dataset_id: str,
    fields: List[str],
    lang: str = "fa",
) -> InlineKeyboardMarkup:
    """Builds inline keyboard for choosing search field (no all-fields button, only specific fields)."""
    rows = []

    # 2 fields per row
    row = []
    for f in fields:
        row.append(
            InlineKeyboardButton(
                text=f,
                callback_data=f"fld:{dataset_id}:{f}",
                style=BTN_DEFAULT,
            )
        )
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)

    # Cancel / Back to datasets button
    rows.append([
        InlineKeyboardButton(
            text=t("back_to_datasets", lang),
            callback_data="nav:datasets",
            style=BTN_DANGER,
        )
    ])

    return InlineKeyboardMarkup(rows)


def build_query_input_keyboard(dataset_id: str, lang: str = "fa") -> InlineKeyboardMarkup:
    """Provides a cancel button while user is typing their search query."""
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                text=t("cancel", lang),
                callback_data=f"nav:field_select:{dataset_id}",
                style=BTN_DANGER,
            )
        ]
    ])


def build_forced_join_keyboard(
    unjoined_channels: List[Dict[str, Any]],
    lang: str = "fa",
) -> InlineKeyboardMarkup:
    """Builds forced-join channels keyboard with URL links and confirmation button."""
    rows = []
    for ch in unjoined_channels:
        title = ch.get("title") or "Channel"
        link = ch.get("invite_link") or "https://t.me"
        rows.append([
            InlineKeyboardButton(
                text=f"{t('join_channel_btn', lang)}: {title}",
                url=link,
            )
        ])

    # Verification check button
    rows.append([
        InlineKeyboardButton(
            text=t("check_join_btn", lang),
            callback_data="fjoin:check",
            style=BTN_SUCCESS,
        )
    ])
    return InlineKeyboardMarkup(rows)


def build_wallet_keyboard(lang: str = "fa") -> InlineKeyboardMarkup:
    """Builds wallet view keyboard."""
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                text=t("btn_buy_coins", lang),
                callback_data="nav:buy",
                style=BTN_SUCCESS,
            ),
            InlineKeyboardButton(
                text=t("btn_payment_history", lang),
                callback_data="nav:pay_history",
                style=BTN_PRIMARY,
            ),
        ],
        [
            InlineKeyboardButton(
                text=t("back_to_datasets", lang),
                callback_data="nav:datasets",
                style=BTN_PRIMARY,
            )
        ]
    ])


def build_packages_keyboard(
    packages: List[Dict[str, Any]],
    lang: str = "fa",
    page: int = 1,
    per_page: int = 6,
) -> InlineKeyboardMarkup:
    """Builds the paginated coin package picker (2 packages per row)."""
    total = len(packages)
    total_pages = max(1, (total + per_page - 1) // per_page)
    page = max(1, min(page, total_pages))

    start = (page - 1) * per_page
    page_items = packages[start : start + per_page]

    rows = []
    row = []
    for pkg in page_items:
        currency = pkg.get("currency") or ""
        price_label = f"{pkg.get('price')} {currency}".strip()
        label = f"{pkg.get('name')} — {pkg.get('coins')} ⛁ ({price_label})"
        row.append(
            InlineKeyboardButton(
                text=label,
                callback_data=f"buy:{pkg.get('id')}",
                style=BTN_DEFAULT,
            )
        )
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)

    if total_pages > 1:
        nav_row = []
        if page > 1:
            nav_row.append(InlineKeyboardButton(text="<", callback_data=f"buy_p:{page - 1}", style=BTN_PRIMARY))
        nav_row.append(InlineKeyboardButton(text=f"{page} / {total_pages}", callback_data="noop"))
        if page < total_pages:
            nav_row.append(InlineKeyboardButton(text=">", callback_data=f"buy_p:{page + 1}", style=BTN_PRIMARY))
        rows.append(nav_row)

    rows.append([
        InlineKeyboardButton(text=t("btn_payment_history", lang), callback_data="nav:pay_history", style=BTN_PRIMARY),
        InlineKeyboardButton(text=t("btn_main_menu", lang), callback_data="nav:main_menu", style=BTN_DANGER),
    ])
    return InlineKeyboardMarkup(rows)


def build_package_pay_keyboard(tx_id: int, pay_url: str, lang: str = "fa") -> InlineKeyboardMarkup:
    """Payment link button plus a cancel button for a pending purchase."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(text=t("btn_pay_now", lang), url=pay_url)],
        [
            InlineKeyboardButton(
                text=t("cancel", lang),
                callback_data=f"buy_cancel:{tx_id}",
                style=BTN_DANGER,
            )
        ],
    ])


def build_payment_status_keyboard(order_id: str, lang: str = "fa") -> InlineKeyboardMarkup:
    """Re-check button for the payment status deep-link view."""
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                text=t("btn_check_payment", lang),
                callback_data=f"pay_check:{order_id}",
                style=BTN_PRIMARY,
            ),
            InlineKeyboardButton(
                text=t("btn_main_menu", lang),
                callback_data="nav:main_menu",
                style=BTN_DANGER,
            ),
        ]
    ])


def build_payment_history_keyboard(lang: str = "fa") -> InlineKeyboardMarkup:
    """Keyboard for the user's payment history view."""
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                text=t("btn_buy_coins", lang),
                callback_data="nav:buy",
                style=BTN_SUCCESS,
            ),
            InlineKeyboardButton(
                text=t("btn_main_menu", lang),
                callback_data="nav:main_menu",
                style=BTN_DANGER,
            ),
        ]
    ])


def build_captcha_keyboard(
    session_token: str,
    all_12_emojis: List[str],
    selected_emojis: List[str],
    nonce: str,
    lang: str = "fa",
) -> InlineKeyboardMarkup:
    """
    Builds the 12-button anti-bot captcha grid (4 rows of 3 buttons).
    Shuffles positions on every click to defeat automated bot coordinates.
    """
    shuffled_indices = list(range(len(all_12_emojis)))
    random.shuffle(shuffled_indices)

    rows = []
    current_row = []

    for idx in shuffled_indices:
        emoji = all_12_emojis[idx]
        is_selected = emoji in selected_emojis
        label = f"[✓] {emoji}" if is_selected else emoji
        style = BTN_SUCCESS if is_selected else BTN_DEFAULT
        cb_data = f"cap:{session_token}:{idx}:{nonce}"
        current_row.append(InlineKeyboardButton(text=label, callback_data=cb_data, style=style))
        if len(current_row) == 3:
            rows.append(current_row)
            current_row = []

    if current_row:
        rows.append(current_row)

    # Cancel button at bottom with DANGER style
    rows.append([
        InlineKeyboardButton(
            text=t("cancel", lang),
            callback_data=f"cap_cancel:{session_token}",
            style=BTN_DANGER,
        )
    ])

    return InlineKeyboardMarkup(rows)


def build_results_keyboard(
    dataset_id: str,
    field: str,
    page: int,
    total_pages: int,
    lang: str = "fa",
) -> InlineKeyboardMarkup:
    """Builds pagination and navigation buttons for search results."""
    rows = []

    if total_pages > 1:
        nav_row = []
        if page > 1:
            nav_row.append(
                InlineKeyboardButton(
                    text=t("prev_page", lang),
                    callback_data=f"res_p:{page - 1}",
                    style=BTN_PRIMARY,
                )
            )
        nav_row.append(
            InlineKeyboardButton(
                text=f"{page} / {total_pages}",
                callback_data="noop",
            )
        )
        if page < total_pages:
            nav_row.append(
                InlineKeyboardButton(
                    text=t("next_page", lang),
                    callback_data=f"res_p:{page + 1}",
                    style=BTN_PRIMARY,
                )
            )
        rows.append(nav_row)

    rows.append([
        InlineKeyboardButton(text=t("new_search", lang), callback_data=f"nav:field_select:{dataset_id}", style=BTN_PRIMARY),
        InlineKeyboardButton(text=t("back_to_datasets", lang), callback_data="nav:datasets", style=BTN_DANGER),
    ])

    return InlineKeyboardMarkup(rows)

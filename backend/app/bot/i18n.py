"""
Concise, professional bilingual messages for XRecon Telegram Bot.
Persian (fa, default) and English (en).
"""
from typing import Dict, Any

MESSAGES: Dict[str, Dict[str, str]] = {
    "fa": {
        "choose_lang": "لطفاً زبان خود را انتخاب کنید:\nPlease select your language:",
        "welcome": (
            "**سامانه جستجوی سریع XRecon**\n"
            "رکوردهای آماده: **{total_rows}** در **{dataset_count}** دیتاست\n"
            "موجودی کیف پول شما: **{coins}** سکه\n\n"
            "جهت شروع، گزینه مورد نظر را انتخاب کنید:"
        ),
        "btn_search_datasets": "جستجو در دیتاست‌ها",
        "btn_main_menu": "بازگشت به منوی اصلی",
        "select_dataset": "دیتاست مورد نظر را برای جستجو انتخاب کنید:",
        "dataset_info": (
            "دیتاست: **{name}** ({rows} رکورد)\n"
            "موجودی شما: **{coins}** سکه | هزینه هر صفحه: **{cost}** سکه\n\n"
            "فیلد مورد نظر برای جستجو را انتخاب کنید:"
        ),
        "all_fields": "همه فیلدها",
        "enter_query": (
            "عبارت جستجو را در فیلد **{field}** ارسال کنید:\n"
            "هزینه هر صفحه نتیجه: **{cost}** سکه (تنها در صورت یافتن رکورد کسر می‌شود)\n"
            "موجودی کیف پول شما: **{coins}** سکه"
        ),
        "captcha_title": "احراز هویت ضد ربات",
        "captcha_desc": "6 مورد نمایش داده شده در تصویر را انتخاب کنید:",
        "captcha_progress": "انتخاب شده: **{count} از 6**",
        "captcha_wrong": "مورد انتخابی نادرست بود! (تلاش {fails} از 3)",
        "captcha_banned": "به دلیل 3 خطا، دسترسی شما به مدت **{duration}** محدود شد.",
        "searching": "در حال جستجو...",
        "results_header": (
            "نتایج: **{dataset}** | کوئری: `{query}`\n"
            "یافت شده: **{total}** رکورد ({took} ms) | صفحه {page} از {total_pages}\n"
            "هزینه کسر شده: **{cost}** سکه | موجودی باقی‌مانده: **{coins}** سکه\n"
            "──────────────────"
        ),
        "no_results": "هیچ رکوردی برای `{query}` یافت نشد.\n(سکه‌ای از حساب شما کسر نشد)",
        "secure_results_sent": (
            "نتایج جستجو به صورت امن و محافظت‌شده در ربات مجزا ارسال شد.\n"
            "بات `{bot}`\n\n"
            "پیام دریافتی **غیرقابل فوروارد و کپی** است (Protect Content فعال).\n"
            "برای دیدن نتایج به ربات مجزا مراجعه کنید."
        ),
        "secure_results_failed": (
            "ارسال نتایج امن با خطا مواجه شد.\n\n"
            "احتمالاً شما هنوز ربات مجزای نمایش نتایج را استارت نکرده‌اید.\n"
            "روی دکمه زیر بزنید و سپس `/start` بزنید، بعد دکمه **تلاش مجدد** را بزنید."
        ),
        "btn_open_result_bot": "باز کردن ربات نمایش نتایج",
        "btn_retry_delivery": "تلاش مجدد ارسال",
        "insufficient_coins": (
            "موجودی سکه شما کافی نیست!\n\n"
            "موجودی فعلی: **{coins}** سکه\n"
            "هزینه این جستجو: **{cost}** سکه\n\n"
            "برای دریافت سکه رایگان می‌توانید از لینک زیرمجموعه‌گیری خود استفاده کنید."
        ),
        "forced_join_prompt": (
            "جهت استفاده از ربات، لطفاً ابتدا در کانال‌های زیر عضو شوید:\n\n"
            "پس از عضویت، دکمه «تایید عضویت» را بزنید."
        ),
        "forced_join_not_completed": "هنوز در تمام کانال‌ها عضو نشده‌اید! لطفاً عضو شوید و مجدداً تلاش کنید.",
        "forced_join_verified": "عضویت شما در کانال‌ها با موفقیت تایید شد.",
        "join_channel_btn": "عضویت در کانال",
        "check_join_btn": "تایید عضویت",
        "wallet_info": (
            "**کیف پول و امتیازات شما**\n\n"
            "موجودی فعلی: **{coins}** سکه\n"
            "کل سکه‌های مصرف شده: **{spent}** سکه\n"
            "تعداد دعوتی‌های شما: **{ref_count}** نفر\n\n"
            "لینک اختصاصی دعوت شما:\n"
            "`{ref_link}`\n\n"
            "با دعوت هر کاربر جدید، **{reward}** سکه رایگان دریافت می‌کنید!"
        ),
        "referral_reward_notify": (
            "یک کاربر جدید با لینک دعوت شما عضو ربات شد!\n"
            "پاداش: **+{reward}** سکه به کیف پول شما افزوده شد.\n"
            "موجودی فعلی: **{coins}** سکه"
        ),
        "prev_page": "< قبلی",
        "next_page": "بعدی >",
        "back_to_datasets": "بازگشت به دیتاست‌ها",
        "back_to_fields": "انتخاب فیلد",
        "new_search": "جستجوی جدید",
        "switch_lang": "تغییر زبان (EN)",
        "cancel": "انصراف",
        "btn_wallet": "کیف پول و دعوت دوستان",
        "btn_gift_code": "ثبت کد هدیه",
        "user_banned": "حساب کاربری شما مسدود شده است. جهت پیگیری با پشتیبانی تماس بگیرید.",
        "prompt_gift_code": "لطفاً کد هدیه خود را ارسال کنید:\n(برای انصراف دکمه زیر را لمس کنید)",
        "gift_code_success": (
            "کد هدیه با موفقیت فعال شد!\n"
            "پاداش: **+{coins}** سکه به کیف پول شما اضافه شد.\n"
            "موجودی فعلی: **{new_balance}** سکه"
        ),
        "gift_code_invalid": "کد هدیه وارد شده نامعتبر است.",
        "gift_code_not_found": "کد هدیه مورد نظر یافت نشد.",
        "gift_code_inactive": "این کد هدیه در حال حاضر غیرفعال است.",
        "gift_code_expired": "مهلت استفاده از این کد هدیه به پایان رسیده است.",
        "gift_code_exhausted": "ظرفیت استفاده از این کد هدیه تکمیل شده است.",
        "gift_code_not_eligible": "این کد هدیه برای حساب کاربری شما قابل استفاده نیست.",
        "gift_code_already_redeemed": "شما قبلاً از این کد هدیه استفاده کرده‌اید.",
        "view_results_in_bot": "مشاهده نتایج (محافظت‌شده)",
        "results_ready_link": (
            "نتایج جستجو آماده است!\n"
            "دیتاست: **{dataset}** | کوئری: `{query}`\n"
            "یافت شده: **{total}** رکورد ({took} ms)\n"
            "هزینه کسر شده: **{cost}** سکه | موجودی: **{coins}** سکه\n\n"
            "جهت مشاهده رکوردهای یافت‌شده به صورت امن و محافظت‌شده، روی دکمه زیر کلیک کنید:"
        ),
        "query_too_short": "طول عبارت جستجو باید حداقل 2 کاراکتر باشد.",
        "query_too_long": "طول عبارت جستجو بیش از حد مجاز است (حداکثر 150 کاراکتر).",
        "query_empty": "لطفاً عبارت مورد نظر برای جستجو را وارد کنید.",
        "query_invalid_symbols": "عبارت جستجو نامعتبر است! لطفاً حروف یا اعداد معتبر وارد کنید.",
        "invalid_username_short": "نام کاربری نامعتبر است! حداقل باید 3 کاراکتر باشد (ارسال تک‌حرفی مانند a مجاز نیست).",
        "invalid_username_chars": "نام کاربری نامعتبر است! فقط از حروف انگلیسی، اعداد، نقطه و خط زیر استفاده کنید.",
        "invalid_phone_short": "شماره تماس نامعتبر است! لطفاً حداقل 7 رقم وارد کنید.",
        "invalid_phone_format": "شماره تماس باید فقط شامل ارقام عددی باشد.",
        "invalid_national_code_short": "کد ملی نامعتبر است! لطفاً حداقل 6 رقم وارد کنید.",
        "invalid_national_code_format": "کد ملی باید فقط شامل ارقام عددی باشد.",
        "invalid_bank_short": "شماره کارت یا حساب نامعتبر است! لطفاً حداقل 6 رقم وارد کنید.",
        "invalid_email_short": "ایمیل نامعتبر است! لطفاً حداقل 4 کاراکتر وارد کنید.",
        "invalid_email_format": "فرمت ایمیل نامعتبر است! مثال: user@example.com",
        "invalid_name_short": "نام یا نام‌خانوادگی نامعتبر است! لطفاً حداقل 2 کاراکتر معتبر وارد کنید.",
        "invalid_name_format": "نام وارد شده باید شامل حروف معتبر باشد.",
        "search_disabled": "این دیتاست در ربات غیرفعال است.",
        "btn_close": "بستن",
        "result_token_expired": "این لینک منقضی شده است. لطفاً دوباره جستجو کنید.",
        "result_not_yours": "این نتایج متعلق به حساب دیگری است و قابل نمایش نیست.",
        "no_more_records": "رکورد دیگری برای این جستجو وجود ندارد.",
        "insufficient_coins_page": "موجودی سکه شما کافی نیست! برای دیدن رکوردهای بعدی لطفاً سکه تهیه کنید. (نیاز: {cost} سکه)",
        "results_header_html": (
            "<b>نتایج: {dataset}</b> | <code>{query}</code>\n"
            "یافت شده: <b>{total}</b> رکورد ({took} ms) | رکورد <b>{page}</b> از <b>{total_pages}</b>\n"
            "هزینه کسر شده: <b>{cost}</b> سکه | موجودی: <b>{coins}</b> سکه\n"
            "──────────────────"
        ),
        # ===== Payments / Coin Purchase =====
        "btn_buy_coins": "خرید سکه",
        "btn_payment_history": "تاریخچه پرداخت",
        "buy_title": "پکیج مورد نظر برای خرید سکه را انتخاب کنید:\n\nموجودی فعلی شما: **{coins}** سکه",
        "buy_unavailable": "در حال حاضر هیچ پکیجی برای خرید موجود نیست.",
        "payments_disabled": "خرید سکه در حال حاضر غیرفعال است. لطفاً بعداً تلاش کنید.",
        "payments_not_configured": "درگاه پرداخت هنوز پیکربندی نشده است. لطفاً با پشتیبانی تماس بگیرید.",
        "payment_invoice_created": (
            "**فاکتور پرداخت ساخته شد**\n\n"
            "پکیج: **{name}**\n"
            "سکه‌ها: **{coins}** سکه\n"
            "مبلغ: **{amount}** {currency}\n\n"
            "پس از پرداخت، سکه‌ها به‌صورت خودکار به کیف پول شما اضافه می‌شوند."
        ),
        "invoice_error": "ساخت فاکتور پرداخت با خطا مواجه شد:\n{error}",
        "btn_pay_now": "پرداخت آنلاین",
        "buy_canceled": "سفارش خرید لغو شد.",
        "buy_cancel_failed": "این سفارش قابل لغو نیست (پرداخت‌شده یا نهایی شده است).",
        "pay_history_title": "**تاریخچه پرداخت‌های شما**\n\n{history}",
        "pay_history_empty": "هنوز هیچ پرداختی برای حساب شما ثبت نشده است.",
        "pay_history_item": "`{date}` | {status_emoji} **{status_label}**\n　• {package_name} → **+{coins}** سکه | **{amount}** {currency}",
        "payment_success_notify": (
            "✅ پرداخت شما با موفقیت تایید شد!\n\n"
            "پکیج: **{package}**\n"
            "**+{coins}** سکه به کیف پول شما اضافه شد.\n"
            "موجودی فعلی: **{balance}** سکه"
        ),
        "payment_success_alert": "پرداخت تایید شد؛ سکه‌ها به کیف پول شما اضافه شدند.",
        "oxapay_key_valid": "Merchant API key is valid.",
        "payment_status_view": (
            "**وضعیت پرداخت**\n\n"
            "پکیج: **{package}**\n"
            "مبلغ: **{amount}** {currency}\n"
            "وضعیت: {status_emoji} **{status_label}**\n"
            "تاریخ: `{date}`"
        ),
        "btn_check_payment": "بررسی وضعیت پرداخت",
        "pay_check_failed": "بررسی وضعیت پرداخت با خطا مواجه شد. لطفاً بعداً تلاش کنید.",
        "pay_status_pending": "در انتظار پرداخت",
        "pay_status_new": "در انتظار انتخاب ارز",
        "pay_status_waiting": "در انتظار واریز",
        "pay_status_paying": "در حال پرداخت",
        "pay_status_paid": "پرداخت شده",
        "pay_status_manual_accept": "تایید شده",
        "pay_status_underpaid": "پرداخت ناقص",
        "pay_status_refunding": "در حال استرداد",
        "pay_status_refunded": "استرداد شده",
        "pay_status_expired": "منقضی شده",
        "pay_status_canceled": "لغو شده",
        "pay_status_failed": "ناموفق",
    },
    "en": {
        "choose_lang": "Please select your language / لطفاً زبان خود را انتخاب کنید:",
        "welcome": (
            "**XRecon Fast Search Engine**\n"
            "Ready records: **{total_rows}** across **{dataset_count}** datasets\n"
            "Your wallet balance: **{coins}** coins\n\n"
            "To begin, choose an option below:"
        ),
        "btn_search_datasets": "Search Datasets",
        "btn_main_menu": "Back to Main Menu",
        "btn_gift_code": "Redeem Gift Code",
        "user_banned": "Your account has been suspended by the administrator.",
        "prompt_gift_code": "Please send your gift code:\n(Or tap Cancel below)",
        "gift_code_success": (
            "Gift code redeemed successfully!\n"
            "Reward: **+{coins}** coins added to your wallet.\n"
            "Current balance: **{new_balance}** coins"
        ),
        "gift_code_invalid": "Invalid gift code.",
        "gift_code_not_found": "Gift code not found.",
        "gift_code_inactive": "This gift code is inactive.",
        "gift_code_expired": "This gift code has expired.",
        "gift_code_exhausted": "This gift code has reached its usage limit.",
        "gift_code_not_eligible": "You are not eligible for this gift code.",
        "gift_code_already_redeemed": "You have already redeemed this gift code.",
        "view_results_in_bot": "View Results (Protected)",
        "results_ready_link": (
            "Search results are ready!\n"
            "Dataset: **{dataset}** | Query: `{query}`\n"
            "Found: **{total}** records ({took} ms)\n"
            "Deducted: **{cost}** coins | Remaining: **{coins}** coins\n\n"
            "Click the button below to view protected results in the display bot:"
        ),
        "select_dataset": "Select a dataset to search:",
        "dataset_info": (
            "Dataset: **{name}** ({rows} rows)\n"
            "Your balance: **{coins}** coins | Cost per page: **{cost}** coins\n\n"
            "Select search field:"
        ),
        "all_fields": "All Fields",
        "enter_query": (
            "Send your search query for field **{field}**:\n"
            "Cost per result page: **{cost}** coins (only deducted if matches are found)\n"
            "Your balance: **{coins}** coins"
        ),
        "captcha_title": "Anti-Bot Verification",
        "captcha_desc": "Select the 6 items shown in the image above:",
        "captcha_progress": "Selected: **{count} of 6**",
        "captcha_wrong": "Incorrect item! (Attempt {fails} of 3)",
        "captcha_banned": "Access restricted for **{duration}** due to 3 failed attempts.",
        "searching": "Searching...",
        "results_header": (
            "Results: **{dataset}** | Query: `{query}`\n"
            "Found: **{total}** records ({took} ms) | Page {page} of {total_pages}\n"
            "Deducted: **{cost}** coins | Remaining balance: **{coins}** coins\n"
            "──────────────────"
        ),
        "no_results": "No records matched query `{query}`.\n(No coins deducted)",
        "secure_results_sent": (
            "Search results were delivered securely via a dedicated protected bot: `{bot}`\n\n"
            "The delivered message is **forward-proof and copy-proof** (Protect Content enabled).\n"
            "Switch to the dedicated bot to view results."
        ),
        "secure_results_failed": (
            "Failed to deliver protected results.\n\n"
            "You may not have started the dedicated Result Display Bot yet.\n"
            "Tap the button below, send `/start`, then tap **Retry Delivery**."
        ),
        "btn_open_result_bot": "Open Result Bot",
        "btn_retry_delivery": "Retry Delivery",
        "insufficient_coins": (
            "Insufficient coins!\n\n"
            "Current balance: **{coins}** coins\n"
            "Required cost: **{cost}** coins\n\n"
            "You can invite friends using your referral link to earn free coins."
        ),
        "forced_join_prompt": (
            "To use this bot, please join the following required channels first:\n\n"
            "After joining, tap 'Verify Membership'."
        ),
        "forced_join_not_completed": "You have not joined all channels yet! Please join and try again.",
        "forced_join_verified": "Your channel membership has been verified.",
        "join_channel_btn": "Join Channel",
        "check_join_btn": "Verify Membership",
        "wallet_info": (
            "**Your Wallet & Referrals**\n\n"
            "Current balance: **{coins}** coins\n"
            "Total spent: **{spent}** coins\n"
            "Referred users: **{ref_count}**\n\n"
            "Your unique referral link:\n"
            "`{ref_link}`\n\n"
            "Earn **{reward}** free coins for every new user invited!"
        ),
        "referral_reward_notify": (
            "A new user joined using your invite link!\n"
            "Reward: **+{reward}** coins added to your wallet.\n"
            "New balance: **{coins}** coins"
        ),
        "prev_page": "< Prev",
        "next_page": "Next >",
        "back_to_datasets": "Back to Datasets",
        "back_to_fields": "Select Field",
        "new_search": "New Search",
        "switch_lang": "Switch Language (FA)",
        "cancel": "Cancel",
        "btn_wallet": "Wallet & Referrals",
        "query_too_short": "Query must be at least 2 characters long.",
        "query_too_long": "Query is too long (maximum 150 characters).",
        "query_empty": "Please enter a search query.",
        "query_invalid_symbols": "Invalid query! Please enter valid letters or numbers.",
        "invalid_username_short": "Invalid username! Must be at least 3 characters long (single characters like 'a' are not allowed).",
        "invalid_username_chars": "Invalid username! Only letters, numbers, dots, and underscores are allowed.",
        "invalid_phone_short": "Invalid phone number! Please enter at least 7 digits.",
        "invalid_phone_format": "Phone number must contain only numeric digits.",
        "invalid_national_code_short": "Invalid national code! Please enter at least 6 digits.",
        "invalid_national_code_format": "National code must contain only numeric digits.",
        "invalid_bank_short": "Invalid card or account number! Please enter at least 6 digits.",
        "invalid_email_short": "Invalid email! Please enter at least 4 characters.",
        "invalid_email_format": "Invalid email format! Example: user@example.com",
        "invalid_name_short": "Invalid name! Please enter at least 2 characters.",
        "invalid_name_format": "Name must contain valid characters.",
        "search_disabled": "This dataset is currently disabled.",
        "btn_close": "Close",
        "result_token_expired": "This link has expired. Please search again.",
        "result_not_yours": "These results belong to another account and cannot be displayed.",
        "no_more_records": "No more records found for this query.",
        "insufficient_coins_page": "Insufficient coins! Please purchase coins to view more records. (Required: {cost} coins)",
        "results_header_html": (
            "<b>Results: {dataset}</b> | <code>{query}</code>\n"
            "Found: <b>{total}</b> records ({took} ms) | Record <b>{page}</b> of <b>{total_pages}</b>\n"
            "Cost deducted: <b>{cost}</b> coins | Balance: <b>{coins}</b> coins\n"
            "──────────────────"
        ),
        # ===== Payments / Coin Purchase =====
        "btn_buy_coins": "Buy Coins",
        "btn_payment_history": "Payment History",
        "buy_title": "Select a package to purchase coins:\n\nYour current balance: **{coins}** coins",
        "buy_unavailable": "No packages are available for purchase right now.",
        "payments_disabled": "Coin purchases are currently disabled. Please try again later.",
        "payments_not_configured": "The payment gateway is not configured yet. Please contact support.",
        "payment_invoice_created": (
            "**Payment invoice created**\n\n"
            "Package: **{name}**\n"
            "Coins: **{coins}**\n"
            "Amount: **{amount}** {currency}\n\n"
            "After payment, coins are automatically credited to your wallet."
        ),
        "invoice_error": "Payment invoice creation failed:\n{error}",
        "btn_pay_now": "Pay Online",
        "buy_canceled": "Purchase order canceled.",
        "buy_cancel_failed": "This order cannot be canceled (already paid or final).",
        "pay_history_title": "**Your Payment History**\n\n{history}",
        "pay_history_empty": "No payments have been recorded for your account yet.",
        "pay_history_item": "`{date}` | {status_emoji} **{status_label}**\n　• {package_name} → **+{coins}** coins | **{amount}** {currency}",
        "payment_success_notify": (
            "✅ Your payment was confirmed!\n\n"
            "Package: **{package}**\n"
            "**+{coins}** coins were added to your wallet.\n"
            "Current balance: **{balance}** coins"
        ),
        "payment_success_alert": "Payment confirmed; coins have been credited to your wallet.",
        "oxapay_key_valid": "Merchant API key is valid.",
        "payment_status_view": (
            "**Payment Status**\n\n"
            "Package: **{package}**\n"
            "Amount: **{amount}** {currency}\n"
            "Status: {status_emoji} **{status_label}**\n"
            "Date: `{date}`"
        ),
        "btn_check_payment": "Check Payment Status",
        "pay_check_failed": "Payment status check failed. Please try again later.",
        "pay_status_pending": "Awaiting payment",
        "pay_status_new": "Awaiting currency choice",
        "pay_status_waiting": "Awaiting deposit",
        "pay_status_paying": "Paying",
        "pay_status_paid": "Paid",
        "pay_status_manual_accept": "Confirmed",
        "pay_status_underpaid": "Underpaid",
        "pay_status_refunding": "Refunding",
        "pay_status_refunded": "Refunded",
        "pay_status_expired": "Expired",
        "pay_status_canceled": "Canceled",
        "pay_status_failed": "Failed",
    },
}


def t(key: str, lang: str = "en", **kwargs) -> str:
    """Retrieve translated string with optional formatting. Fallback is English."""
    lang_dict = MESSAGES.get(lang) or MESSAGES.get("en") or MESSAGES["fa"]
    text = lang_dict.get(key) or MESSAGES.get("en", {}).get(key) or MESSAGES["fa"].get(key, key)
    if kwargs:
        try:
            return text.format(**kwargs)
        except Exception:
            return text
    return text

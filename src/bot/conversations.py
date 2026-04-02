"""
/newalert conversation flow.

ORIGIN → DESTINATION → TRIP_TYPE → DATE_MODE →
  ├─ specific    → OUTBOUND_DATE
  ├─ whole_month → FLEX_MONTH
  ├─ weekends    → FLEX_RANGE_START → FLEX_RANGE_END
  └─ flexible    → FLEX_CENTER_DATE
→ [RETURN_DATE if return trip]
→ CABIN_CLASS → MAX_STOPS → ADULTS → CURRENCY → TARGET_PRICE → NOTIF_FREQ → CONFIRM
"""
import calendar
import logging
import re
from datetime import datetime, date

from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import (
    CallbackQueryHandler, CommandHandler, ContextTypes,
    ConversationHandler, MessageHandler, filters,
)

from config import CABIN_CLASS_MAP, STOPS_MAP
from src.bot.keyboards import (
    adults_keyboard, cabin_class_keyboard, cancel_keyboard,
    confirm_keyboard, currency_keyboard, date_mode_keyboard,
    notification_freq_keyboard, stops_keyboard, trip_type_keyboard,
)
from src.models.alert import FlightAlert
from src.services.firebase_service import FirebaseService

logger = logging.getLogger(__name__)

(
    ORIGIN, DESTINATION, TRIP_TYPE, DATE_MODE,
    OUTBOUND_DATE, FLEX_MONTH, FLEX_RANGE_START, FLEX_RANGE_END, FLEX_CENTER_DATE,
    RETURN_DATE, CABIN_CLASS, MAX_STOPS, ADULTS, CURRENCY, TARGET_PRICE, NOTIF_FREQ, CONFIRM,
) = range(17)

IATA_RE = re.compile(r"^[A-Z]{3}$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

MONTH_FORMATS = ["%Y-%m", "%m/%Y", "%B %Y", "%b %Y"]


def _today() -> date:
    return datetime.utcnow().date()


def _is_future_date(date_str: str) -> bool:
    try:
        return datetime.strptime(date_str, "%Y-%m-%d").date() >= _today()
    except ValueError:
        return False


def _parse_month(text: str) -> "tuple[str, str] | None":
    """Parse month input into (YYYY-MM, display_label). Returns None if invalid."""
    text = text.strip()
    for fmt in MONTH_FORMATS:
        try:
            d = datetime.strptime(text, fmt)
            today = _today()
            # Accept if month is current or future
            if (d.year, d.month) >= (today.year, today.month):
                return d.strftime("%Y-%m"), d.strftime("%B %Y")
        except ValueError:
            continue
    return None


def _after_flex_dates(context: ContextTypes.DEFAULT_TYPE) -> int:
    """Return the next state after outbound flex collection (RETURN_DATE or CABIN_CLASS)."""
    if context.user_data.get("trip_type") == "return":
        return RETURN_DATE
    context.user_data["return_date"] = None
    return CABIN_CLASS


# ── Step 1: Origin ────────────────────────────────────────────────────────────

async def newalert_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.clear()
    await update.message.reply_text(
        "🛫 *New Flight Alert*\n\nStep 1 — Enter the *origin airport* IATA code:\n_(e.g. `HKG`, `LHR`, `JFK`)_",
        parse_mode=ParseMode.MARKDOWN, reply_markup=cancel_keyboard(),
    )
    return ORIGIN


async def got_origin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    code = update.message.text.strip().upper()
    if not IATA_RE.match(code):
        await update.message.reply_text(
            "❌ Please enter a valid 3-letter IATA code (e.g. `HKG`).",
            parse_mode=ParseMode.MARKDOWN, reply_markup=cancel_keyboard(),
        )
        return ORIGIN
    context.user_data["origin"] = code
    await update.message.reply_text(
        f"✅ Origin: *{code}*\n\nStep 2 — Enter the *destination* IATA code:",
        parse_mode=ParseMode.MARKDOWN, reply_markup=cancel_keyboard(),
    )
    return DESTINATION


# ── Step 2: Destination ───────────────────────────────────────────────────────

async def got_destination(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    code = update.message.text.strip().upper()
    if not IATA_RE.match(code):
        await update.message.reply_text(
            "❌ Please enter a valid 3-letter IATA code (e.g. `LHR`).",
            parse_mode=ParseMode.MARKDOWN, reply_markup=cancel_keyboard(),
        )
        return DESTINATION
    if code == context.user_data.get("origin"):
        await update.message.reply_text("❌ Destination must differ from origin.", reply_markup=cancel_keyboard())
        return DESTINATION
    context.user_data["destination"] = code
    await update.message.reply_text(
        f"✅ Destination: *{code}*\n\nStep 3 — Choose trip type:",
        parse_mode=ParseMode.MARKDOWN, reply_markup=trip_type_keyboard(),
    )
    return TRIP_TYPE


# ── Step 3: Trip type ─────────────────────────────────────────────────────────

async def got_trip_type(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    trip_type = "one_way" if query.data == "trip_one_way" else "return"
    context.user_data["trip_type"] = trip_type
    label = "One-way ✈️" if trip_type == "one_way" else "Return 🔄"
    await query.edit_message_text(
        f"✅ Trip type: *{label}*\n\nStep 4 — How do you want to search dates?",
        parse_mode=ParseMode.MARKDOWN, reply_markup=date_mode_keyboard(),
    )
    return DATE_MODE


# ── Step 4: Date mode ─────────────────────────────────────────────────────────

async def got_date_mode(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    mode = query.data.removeprefix("datemode_")
    context.user_data["date_mode"] = mode

    if mode == "specific":
        await query.edit_message_text(
            "✅ Mode: *Specific date*\n\nStep 5 — Enter the *outbound date* (YYYY-MM-DD):\n_(e.g. `2025-08-15`)_",
            parse_mode=ParseMode.MARKDOWN, reply_markup=cancel_keyboard(),
        )
        return OUTBOUND_DATE

    if mode == "whole_month":
        await query.edit_message_text(
            "✅ Mode: *Whole month* — checks every day and alerts on cheapest\n\n"
            "Step 5 — Enter the *month and year*:\n_(e.g. `July 2025` or `2025-07`)_",
            parse_mode=ParseMode.MARKDOWN, reply_markup=cancel_keyboard(),
        )
        return FLEX_MONTH

    if mode == "weekends":
        await query.edit_message_text(
            "✅ Mode: *Weekends* — checks all Sat/Sun in a date range\n\n"
            "Step 5a — Enter the *range start date* (YYYY-MM-DD):",
            parse_mode=ParseMode.MARKDOWN, reply_markup=cancel_keyboard(),
        )
        return FLEX_RANGE_START

    if mode == "flexible":
        await query.edit_message_text(
            "✅ Mode: *±3 days flexible* — checks 7 dates around your preferred date\n\n"
            "Step 5 — Enter your *preferred date* (YYYY-MM-DD):",
            parse_mode=ParseMode.MARKDOWN, reply_markup=cancel_keyboard(),
        )
        return FLEX_CENTER_DATE

    return DATE_MODE


# ── Step 5 variants ───────────────────────────────────────────────────────────

async def got_outbound_date(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    date_str = update.message.text.strip()
    if not DATE_RE.match(date_str) or not _is_future_date(date_str):
        await update.message.reply_text(
            "❌ Please enter a valid future date in YYYY-MM-DD format.",
            reply_markup=cancel_keyboard(),
        )
        return OUTBOUND_DATE
    context.user_data["outbound_date"] = date_str
    next_state = _after_flex_dates(context)
    if next_state == RETURN_DATE:
        await update.message.reply_text(
            f"✅ Outbound: *{date_str}*\n\nStep 6 — Enter the *return date* (YYYY-MM-DD):",
            parse_mode=ParseMode.MARKDOWN, reply_markup=cancel_keyboard(),
        )
    else:
        await update.message.reply_text(
            f"✅ Outbound: *{date_str}*\n\nStep 6 — Choose *cabin class*:",
            parse_mode=ParseMode.MARKDOWN, reply_markup=cabin_class_keyboard(),
        )
    return next_state


async def got_flex_month(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    result = _parse_month(update.message.text)
    if not result:
        await update.message.reply_text(
            "❌ Please enter a valid future month, e.g. `July 2025` or `2025-07`.",
            parse_mode=ParseMode.MARKDOWN, reply_markup=cancel_keyboard(),
        )
        return FLEX_MONTH
    month_code, month_label = result
    context.user_data["flex_month"] = month_code
    next_state = _after_flex_dates(context)
    if next_state == RETURN_DATE:
        await update.message.reply_text(
            f"✅ Month: *{month_label}*\n\nStep 6 — Enter the *fixed return date* (YYYY-MM-DD):",
            parse_mode=ParseMode.MARKDOWN, reply_markup=cancel_keyboard(),
        )
    else:
        await update.message.reply_text(
            f"✅ Month: *{month_label}*\n\nStep 6 — Choose *cabin class*:",
            parse_mode=ParseMode.MARKDOWN, reply_markup=cabin_class_keyboard(),
        )
    return next_state


async def got_flex_range_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    date_str = update.message.text.strip()
    if not DATE_RE.match(date_str) or not _is_future_date(date_str):
        await update.message.reply_text(
            "❌ Please enter a valid future date in YYYY-MM-DD format.",
            reply_markup=cancel_keyboard(),
        )
        return FLEX_RANGE_START
    context.user_data["flex_range_start"] = date_str
    await update.message.reply_text(
        f"✅ Range start: *{date_str}*\n\nStep 5b — Enter the *range end date* (YYYY-MM-DD):",
        parse_mode=ParseMode.MARKDOWN, reply_markup=cancel_keyboard(),
    )
    return FLEX_RANGE_END


async def got_flex_range_end(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    date_str = update.message.text.strip()
    start = context.user_data.get("flex_range_start", "")
    if not DATE_RE.match(date_str):
        await update.message.reply_text(
            "❌ Please enter a valid date in YYYY-MM-DD format.", reply_markup=cancel_keyboard(),
        )
        return FLEX_RANGE_END
    if date_str <= start:
        await update.message.reply_text(
            f"❌ End date must be after start date ({start}).", reply_markup=cancel_keyboard(),
        )
        return FLEX_RANGE_END
    context.user_data["flex_range_end"] = date_str
    next_state = _after_flex_dates(context)
    if next_state == RETURN_DATE:
        await update.message.reply_text(
            f"✅ Range: *{start} – {date_str}*\n\nStep 6 — Enter the *fixed return date* (YYYY-MM-DD):",
            parse_mode=ParseMode.MARKDOWN, reply_markup=cancel_keyboard(),
        )
    else:
        await update.message.reply_text(
            f"✅ Range: *{start} – {date_str}*\n\nStep 6 — Choose *cabin class*:",
            parse_mode=ParseMode.MARKDOWN, reply_markup=cabin_class_keyboard(),
        )
    return next_state


async def got_flex_center_date(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    date_str = update.message.text.strip()
    if not DATE_RE.match(date_str) or not _is_future_date(date_str):
        await update.message.reply_text(
            "❌ Please enter a valid future date in YYYY-MM-DD format.", reply_markup=cancel_keyboard(),
        )
        return FLEX_CENTER_DATE
    context.user_data["flex_center_date"] = date_str
    next_state = _after_flex_dates(context)
    if next_state == RETURN_DATE:
        await update.message.reply_text(
            f"✅ Center date: *{date_str}* (will check ±3 days)\n\nStep 6 — Enter the *fixed return date* (YYYY-MM-DD):",
            parse_mode=ParseMode.MARKDOWN, reply_markup=cancel_keyboard(),
        )
    else:
        await update.message.reply_text(
            f"✅ Center date: *{date_str}* (will check ±3 days)\n\nStep 6 — Choose *cabin class*:",
            parse_mode=ParseMode.MARKDOWN, reply_markup=cabin_class_keyboard(),
        )
    return next_state


# ── Return date ───────────────────────────────────────────────────────────────

async def got_return_date(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    date_str = update.message.text.strip()
    if not DATE_RE.match(date_str) or not _is_future_date(date_str):
        await update.message.reply_text(
            "❌ Please enter a valid future date in YYYY-MM-DD format.", reply_markup=cancel_keyboard(),
        )
        return RETURN_DATE
    # For specific mode, validate return > outbound
    if context.user_data.get("date_mode") == "specific":
        outbound = context.user_data.get("outbound_date", "")
        if date_str <= outbound:
            await update.message.reply_text(
                f"❌ Return date must be after outbound date ({outbound}).", reply_markup=cancel_keyboard(),
            )
            return RETURN_DATE
    context.user_data["return_date"] = date_str
    await update.message.reply_text(
        f"✅ Return date: *{date_str}*\n\nStep 7 — Choose *cabin class*:",
        parse_mode=ParseMode.MARKDOWN, reply_markup=cabin_class_keyboard(),
    )
    return CABIN_CLASS


# ── Remaining steps (unchanged logic, updated step numbers) ───────────────────

async def got_cabin_class(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    label = query.data.removeprefix("cabin_")
    cabin_name, cabin_api = CABIN_CLASS_MAP[label]
    context.user_data["cabin_class"] = cabin_name
    context.user_data["cabin_class_api"] = cabin_api
    await query.edit_message_text(
        f"✅ Cabin: *{label}*\n\nStep 8 — Choose *maximum stops*:",
        parse_mode=ParseMode.MARKDOWN, reply_markup=stops_keyboard(),
    )
    return MAX_STOPS


async def got_stops(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    label = query.data.removeprefix("stops_")
    context.user_data["max_stops"] = STOPS_MAP[label]
    await query.edit_message_text(
        f"✅ Stops: *{label}*\n\nStep 9 — Choose *number of adults*:",
        parse_mode=ParseMode.MARKDOWN, reply_markup=adults_keyboard(),
    )
    return ADULTS


async def got_adults(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    adults = int(query.data.removeprefix("adults_"))
    context.user_data["adults"] = adults
    await query.edit_message_text(
        f"✅ Adults: *{adults}*\n\nStep 10 — Choose *currency*:",
        parse_mode=ParseMode.MARKDOWN, reply_markup=currency_keyboard(),
    )
    return CURRENCY


async def got_currency(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    currency = query.data.removeprefix("currency_")
    context.user_data["currency"] = currency
    await query.edit_message_text(
        f"✅ Currency: *{currency}*\n\nStep 11 — Enter your *target price* (number only):\n_(Alert fires when price ≤ this)_",
        parse_mode=ParseMode.MARKDOWN, reply_markup=cancel_keyboard(),
    )
    return TARGET_PRICE


async def got_target_price(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = update.message.text.strip().replace(",", "")
    try:
        price = float(text)
        if price <= 0:
            raise ValueError
    except ValueError:
        await update.message.reply_text(
            "❌ Please enter a valid positive number (e.g. `3500`).",
            parse_mode=ParseMode.MARKDOWN, reply_markup=cancel_keyboard(),
        )
        return TARGET_PRICE
    context.user_data["target_price"] = price
    await update.message.reply_text(
        f"✅ Target: *{context.user_data['currency']} {price:,.0f}*\n\nStep 12 — Choose *notification frequency*:",
        parse_mode=ParseMode.MARKDOWN, reply_markup=notification_freq_keyboard(),
    )
    return NOTIF_FREQ


async def got_notif_freq(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    freq = query.data.removeprefix("freq_")
    context.user_data["notification_frequency"] = freq

    d = context.user_data
    stops_label = {0: "Non-stop", 1: "≤1 stop", 2: "Any stops"}[d["max_stops"]]
    cabin_label = d["cabin_class"].replace("_", " ").title()
    freq_label = {"instant": "⚡ Instant", "daily": "📅 Daily", "lowest_only": "📉 Lowest only"}[freq]

    # Build date description
    mode = d.get("date_mode", "specific")
    if mode == "specific":
        date_str = d.get("outbound_date", "?")
        if d.get("return_date"):
            date_str += f" → {d['return_date']}"
    elif mode == "whole_month":
        try:
            from datetime import datetime as dt
            date_str = dt.strptime(d.get("flex_month", ""), "%Y-%m").strftime("%B %Y")
        except Exception:
            date_str = d.get("flex_month", "?")
        if d.get("return_date"):
            date_str += f" (return {d['return_date']})"
    elif mode == "weekends":
        date_str = f"Weekends {d.get('flex_range_start', '?')} – {d.get('flex_range_end', '?')}"
        if d.get("return_date"):
            date_str += f" (return {d['return_date']})"
    else:
        date_str = f"±3 days around {d.get('flex_center_date', '?')}"
        if d.get("return_date"):
            date_str += f" (return {d['return_date']})"

    mode_emoji = {"specific": "📅", "whole_month": "🗓", "weekends": "🏖", "flexible": "🔀"}.get(mode, "📅")

    summary = (
        f"📋 *Alert Summary*\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"🛫 Route: *{d['origin']} → {d['destination']}*"
        + (" ↩" if d["trip_type"] == "return" else "") + "\n"
        f"{mode_emoji} Dates: {date_str}\n"
        f"💺 Class: {cabin_label}\n"
        f"🔀 Stops: {stops_label}\n"
        f"👥 Adults: {d['adults']}\n"
        f"💰 Target: *{d['currency']} {d['target_price']:,.0f}*\n"
        f"🔔 Frequency: {freq_label}\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"Confirm this alert?"
    )
    await query.edit_message_text(summary, parse_mode=ParseMode.MARKDOWN, reply_markup=confirm_keyboard())
    return CONFIRM


async def got_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE, firebase: FirebaseService) -> int:
    query = update.callback_query
    await query.answer()
    if query.data == "confirm_no":
        await query.edit_message_text("❌ Alert creation cancelled.")
        context.user_data.clear()
        return ConversationHandler.END

    d = context.user_data
    user = update.effective_user
    alert = FlightAlert(
        user_id=user.id,
        chat_id=update.effective_chat.id,
        username=user.username,
        origin=d["origin"],
        destination=d["destination"],
        trip_type=d["trip_type"],
        target_price=d["target_price"],
        cabin_class=d["cabin_class"],
        cabin_class_api=d["cabin_class_api"],
        max_stops=d["max_stops"],
        adults=d["adults"],
        currency=d["currency"],
        notification_frequency=d["notification_frequency"],
        date_mode=d.get("date_mode", "specific"),
        outbound_date=d.get("outbound_date"),
        flex_month=d.get("flex_month"),
        flex_range_start=d.get("flex_range_start"),
        flex_range_end=d.get("flex_range_end"),
        flex_center_date=d.get("flex_center_date"),
        return_date=d.get("return_date"),
    )
    alert_id = firebase.create_alert(alert)
    await query.edit_message_text(
        f"✅ *Alert created!*\n\nID: `{alert_id}`\n\n"
        f"You'll be notified when prices drop below *{alert.currency} {alert.target_price:,.0f}*.\n\n"
        f"Use /myalerts to manage your alerts.",
        parse_mode=ParseMode.MARKDOWN,
    )
    context.user_data.clear()
    return ConversationHandler.END


async def cancel_conversation(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text("❌ Alert creation cancelled.")
    else:
        await update.message.reply_text("❌ Alert creation cancelled.")
    context.user_data.clear()
    return ConversationHandler.END


def build_newalert_handler(firebase: FirebaseService) -> ConversationHandler:
    async def _confirm(update, context):
        return await got_confirm(update, context, firebase)

    return ConversationHandler(
        entry_points=[CommandHandler("newalert", newalert_start)],
        states={
            ORIGIN:           [MessageHandler(filters.TEXT & ~filters.COMMAND, got_origin)],
            DESTINATION:      [MessageHandler(filters.TEXT & ~filters.COMMAND, got_destination)],
            TRIP_TYPE:        [CallbackQueryHandler(got_trip_type, pattern="^trip_")],
            DATE_MODE:        [CallbackQueryHandler(got_date_mode, pattern="^datemode_")],
            OUTBOUND_DATE:    [MessageHandler(filters.TEXT & ~filters.COMMAND, got_outbound_date)],
            FLEX_MONTH:       [MessageHandler(filters.TEXT & ~filters.COMMAND, got_flex_month)],
            FLEX_RANGE_START: [MessageHandler(filters.TEXT & ~filters.COMMAND, got_flex_range_start)],
            FLEX_RANGE_END:   [MessageHandler(filters.TEXT & ~filters.COMMAND, got_flex_range_end)],
            FLEX_CENTER_DATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, got_flex_center_date)],
            RETURN_DATE:      [MessageHandler(filters.TEXT & ~filters.COMMAND, got_return_date)],
            CABIN_CLASS:      [CallbackQueryHandler(got_cabin_class, pattern="^cabin_")],
            MAX_STOPS:        [CallbackQueryHandler(got_stops, pattern="^stops_")],
            ADULTS:           [CallbackQueryHandler(got_adults, pattern="^adults_")],
            CURRENCY:         [CallbackQueryHandler(got_currency, pattern="^currency_")],
            TARGET_PRICE:     [MessageHandler(filters.TEXT & ~filters.COMMAND, got_target_price)],
            NOTIF_FREQ:       [CallbackQueryHandler(got_notif_freq, pattern="^freq_")],
            CONFIRM:          [CallbackQueryHandler(_confirm, pattern="^confirm_")],
        },
        fallbacks=[
            CommandHandler("cancel", cancel_conversation),
            CallbackQueryHandler(cancel_conversation, pattern="^conv_cancel$"),
        ],
        allow_reentry=True,
    )

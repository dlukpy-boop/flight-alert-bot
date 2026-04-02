from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from config import CABIN_CLASS_MAP, STOPS_MAP, CURRENCIES
from src.models.alert import FlightAlert


def trip_type_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("✈️ One-way", callback_data="trip_one_way"),
        InlineKeyboardButton("🔄 Return", callback_data="trip_return"),
    ]])


def date_mode_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📅 Specific date", callback_data="datemode_specific")],
        [InlineKeyboardButton("🗓 Whole month", callback_data="datemode_whole_month")],
        [InlineKeyboardButton("🏖 Specific weekends", callback_data="datemode_weekends")],
        [InlineKeyboardButton("🔀 ±3 days flexible", callback_data="datemode_flexible")],
    ])


def cabin_class_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(label, callback_data=f"cabin_{label}")]
        for label in CABIN_CLASS_MAP
    ])


def stops_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(label, callback_data=f"stops_{label}")]
        for label in STOPS_MAP
    ])


def adults_keyboard() -> InlineKeyboardMarkup:
    buttons = [InlineKeyboardButton(str(i), callback_data=f"adults_{i}") for i in range(1, 10)]
    return InlineKeyboardMarkup([buttons[i:i+3] for i in range(0, len(buttons), 3)])


def currency_keyboard() -> InlineKeyboardMarkup:
    buttons = [InlineKeyboardButton(c, callback_data=f"currency_{c}") for c in CURRENCIES]
    return InlineKeyboardMarkup([buttons[i:i+3] for i in range(0, len(buttons), 3)])


def notification_freq_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("⚡ Instant (every check)", callback_data="freq_instant")],
        [InlineKeyboardButton("📅 Daily digest", callback_data="freq_daily")],
        [InlineKeyboardButton("📉 Lowest price only", callback_data="freq_lowest_only")],
    ])


def confirm_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("✅ Confirm", callback_data="confirm_yes"),
        InlineKeyboardButton("❌ Cancel", callback_data="confirm_no"),
    ]])


def cancel_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("🚫 Cancel", callback_data="conv_cancel")
    ]])


def alerts_list_keyboard(alerts: "list[FlightAlert]", action: str) -> InlineKeyboardMarkup:
    rows = []
    for i, alert in enumerate(alerts):
        status = "▶️" if not alert.active else "⏸"
        date_part = alert.outbound_date or alert.flex_month or alert.flex_center_date or "flex"
        label = f"{i+1}. {alert.origin}→{alert.destination} {date_part}"
        if action == "pause":
            label = f"{status} {label}"
        rows.append([InlineKeyboardButton(label, callback_data=f"{action}_{alert.alert_id}")])
    rows.append([InlineKeyboardButton("🚫 Cancel", callback_data="action_cancel")])
    return InlineKeyboardMarkup(rows)


def delete_confirm_keyboard(alert_id: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("🗑 Yes, delete", callback_data=f"confirm_delete_{alert_id}"),
        InlineKeyboardButton("↩️ Keep it", callback_data="action_cancel"),
    ]])

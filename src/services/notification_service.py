import logging
from datetime import datetime, timezone, timedelta
from typing import Optional

from telegram import Bot
from telegram.constants import ParseMode
from telegram.error import TelegramError

from src.models.alert import FlightAlert

logger = logging.getLogger(__name__)

SEARCH_BASE = "https://www.google.com/flights"

DATE_MODE_LABELS = {
    "specific": "Specific date",
    "whole_month": "Whole month",
    "weekends": "Weekends",
    "flexible": "±3 days flexible",
}


class NotificationService:
    def __init__(self, bot: Bot):
        self.bot = bot

    async def send_price_alert(
        self, alert: FlightAlert, current_price: float, best_date: Optional[str] = None
    ) -> bool:
        diff = alert.target_price - current_price
        pct = (diff / alert.target_price) * 100

        cabin_label = alert.cabin_class.replace("_", " ").title()
        stops_label = {0: "Non-stop", 1: "≤1 stop", 2: "Any stops"}[alert.max_stops]
        freq_label = alert.notification_frequency.replace("_", " ").title()
        savings_line = f"🏷 *{pct:.0f}% below your target* (saving ~{alert.currency} {diff:,.0f})"

        # Build date display
        if alert.date_mode == "specific":
            date_line = alert.outbound_date or "?"
            if alert.return_date:
                date_line += f" → {alert.return_date}"
        else:
            mode_label = DATE_MODE_LABELS.get(alert.date_mode, alert.date_mode)
            date_line = f"{alert.date_label()} _{mode_label}_"
            if best_date:
                date_line += f"\n📍 *Cheapest date: {best_date}*"
                if alert.return_date:
                    date_line += f" (return {alert.return_date})"

        text = (
            f"✈️ *Flight Price Alert!*\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"🛫 *{alert.origin}* → *{alert.destination}*"
            + (f" ↩ *{alert.origin}*" if alert.trip_type == "return" else "")
            + f"\n"
            f"📅 {date_line}\n"
            f"💰 Current price: *{alert.currency} {current_price:,.0f}*\n"
            f"🎯 Your target:   {alert.currency} {alert.target_price:,.0f}\n"
            f"{savings_line}\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"🧳 {cabin_label} | {stops_label} | {alert.adults} adult(s)\n"
            f"🔔 Mode: {freq_label}\n\n"
            f"[Search on Google Flights]({SEARCH_BASE})"
        )

        try:
            await self.bot.send_message(
                chat_id=alert.chat_id,
                text=text,
                parse_mode=ParseMode.MARKDOWN,
                disable_web_page_preview=True,
            )
            logger.info("Sent price alert for %s to chat %s", alert.alert_id, alert.chat_id)
            return True
        except TelegramError as e:
            logger.error("Failed to send alert to chat %s: %s", alert.chat_id, e)
            return False

    async def send_check_complete(self, chat_id: int, checked: int, alerted: int) -> None:
        try:
            await self.bot.send_message(
                chat_id=chat_id,
                text=(
                    f"✅ Manual check complete.\n"
                    f"Checked *{checked}* alert(s), triggered *{alerted}* notification(s)."
                ),
                parse_mode=ParseMode.MARKDOWN,
            )
        except TelegramError as e:
            logger.error("Failed to send check-complete message: %s", e)

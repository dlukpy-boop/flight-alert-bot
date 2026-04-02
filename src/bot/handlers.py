import logging

from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import (
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
)

from src.bot.keyboards import (
    alerts_list_keyboard,
    delete_confirm_keyboard,
)
from src.services.firebase_service import FirebaseService
from src.services.scheduler import PriceCheckScheduler
from src.services.notification_service import NotificationService

logger = logging.getLogger(__name__)

HELP_TEXT = """
*Flight Price Alert Bot* ✈️

*Commands:*
/newalert — Create a new price alert
/myalerts — View all your active alerts
/check — Manually check prices now
/pause — Pause or resume an alert
/delete — Delete an alert
/help — Show this help message

*How it works:*
Set a target price for a route and we'll notify you when fares drop below it.
Prices are checked automatically at *08:00, 14:00, and 20:00 HKT*.

*Notification modes:*
• ⚡ Instant — Every time a qualifying price is found
• 📅 Daily — At most once per day
• 📉 Lowest only — Only when a new lowest price is found
"""


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    await update.message.reply_text(
        f"👋 Welcome, *{user.first_name}*!\n\n"
        "I monitor flight prices and alert you when fares drop.\n\n"
        "Use /newalert to set up your first alert, or /help to see all commands.",
        parse_mode=ParseMode.MARKDOWN,
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(HELP_TEXT, parse_mode=ParseMode.MARKDOWN)


async def myalerts_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE, firebase: FirebaseService
) -> None:
    user_id = update.effective_user.id
    alerts = firebase.get_user_alerts(user_id)

    if not alerts:
        await update.message.reply_text(
            "You have no alerts yet. Use /newalert to create one."
        )
        return

    lines = ["📋 *Your Alerts*\n"]
    for i, alert in enumerate(alerts, 1):
        status = "🟢 Active" if alert.active else "⏸ Paused"
        lowest = f"\n   📉 Lowest seen: {alert.currency} {alert.lowest_seen_price:,.0f}" if alert.lowest_seen_price else ""
        lines.append(
            f"*{i}.* {alert.route_label()} — {alert.outbound_date}\n"
            f"   💰 Target: {alert.currency} {alert.target_price:,.0f} | {status}{lowest}\n"
            f"   🔔 {alert.notification_frequency.replace('_', ' ').title()} | ID: `{alert.alert_id}`\n"
        )

    await update.message.reply_text(
        "\n".join(lines),
        parse_mode=ParseMode.MARKDOWN,
    )


async def check_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    scheduler: PriceCheckScheduler,
    notifier: NotificationService,
) -> None:
    user_id = update.effective_user.id
    msg = await update.message.reply_text("🔍 Checking prices for your active alerts...")
    checked, alerted = await scheduler.run_user_checks(user_id)
    await msg.edit_text(
        f"✅ Done! Checked *{checked}* alert(s), sent *{alerted}* notification(s).",
        parse_mode=ParseMode.MARKDOWN,
    )


async def pause_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE, firebase: FirebaseService
) -> None:
    user_id = update.effective_user.id
    alerts = firebase.get_user_alerts(user_id)
    if not alerts:
        await update.message.reply_text("You have no alerts to pause/resume.")
        return
    await update.message.reply_text(
        "Choose an alert to toggle pause/resume:",
        reply_markup=alerts_list_keyboard(alerts, "pause"),
    )


async def delete_command(
    update: Update, context: ContextTypes.DEFAULT_TYPE, firebase: FirebaseService
) -> None:
    user_id = update.effective_user.id
    alerts = firebase.get_user_alerts(user_id)
    if not alerts:
        await update.message.reply_text("You have no alerts to delete.")
        return
    await update.message.reply_text(
        "Choose an alert to delete:",
        reply_markup=alerts_list_keyboard(alerts, "delete"),
    )


# ── Callback query handlers ───────────────────────────────────────────────────

async def handle_pause_callback(
    update: Update, context: ContextTypes.DEFAULT_TYPE, firebase: FirebaseService
) -> None:
    query = update.callback_query
    await query.answer()
    alert_id = query.data.removeprefix("pause_")
    alert = firebase.get_alert(alert_id)

    if not alert or alert.user_id != update.effective_user.id:
        await query.edit_message_text("⚠️ Alert not found or access denied.")
        return

    new_state = not alert.active
    firebase.toggle_alert(alert_id, new_state)
    status = "▶️ resumed" if new_state else "⏸ paused"
    await query.edit_message_text(
        f"Alert *{alert.origin}→{alert.destination}* ({alert.outbound_date}) has been {status}.",
        parse_mode=ParseMode.MARKDOWN,
    )


async def handle_delete_callback(
    update: Update, context: ContextTypes.DEFAULT_TYPE, firebase: FirebaseService
) -> None:
    query = update.callback_query
    await query.answer()
    alert_id = query.data.removeprefix("delete_")
    alert = firebase.get_alert(alert_id)

    if not alert or alert.user_id != update.effective_user.id:
        await query.edit_message_text("⚠️ Alert not found or access denied.")
        return

    await query.edit_message_text(
        f"🗑 Delete alert *{alert.origin}→{alert.destination}* on {alert.outbound_date}?\nThis cannot be undone.",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=delete_confirm_keyboard(alert_id),
    )


async def handle_confirm_delete_callback(
    update: Update, context: ContextTypes.DEFAULT_TYPE, firebase: FirebaseService
) -> None:
    query = update.callback_query
    await query.answer()
    alert_id = query.data.removeprefix("confirm_delete_")
    alert = firebase.get_alert(alert_id)

    if not alert or alert.user_id != update.effective_user.id:
        await query.edit_message_text("⚠️ Alert not found or access denied.")
        return

    firebase.delete_alert(alert_id)
    await query.edit_message_text(
        f"🗑 Alert *{alert.origin}→{alert.destination}* deleted.",
        parse_mode=ParseMode.MARKDOWN,
    )


async def handle_action_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("↩️ Action cancelled.")


def register_handlers(application, firebase: FirebaseService, scheduler: PriceCheckScheduler, notifier: NotificationService) -> None:
    """Register all command and callback handlers on the Application."""
    from functools import partial

    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("help", help_command))

    application.add_handler(
        CommandHandler("myalerts", partial(myalerts_command, firebase=firebase))
    )
    application.add_handler(
        CommandHandler("check", partial(check_command, scheduler=scheduler, notifier=notifier))
    )
    application.add_handler(
        CommandHandler("pause", partial(pause_command, firebase=firebase))
    )
    application.add_handler(
        CommandHandler("delete", partial(delete_command, firebase=firebase))
    )

    # Callback queries
    application.add_handler(
        CallbackQueryHandler(partial(handle_pause_callback, firebase=firebase), pattern=r"^pause_(?!.*confirm)")
    )
    application.add_handler(
        CallbackQueryHandler(partial(handle_delete_callback, firebase=firebase), pattern=r"^delete_(?!confirm)")
    )
    application.add_handler(
        CallbackQueryHandler(partial(handle_confirm_delete_callback, firebase=firebase), pattern=r"^confirm_delete_")
    )
    application.add_handler(
        CallbackQueryHandler(handle_action_cancel, pattern="^action_cancel$")
    )

import asyncio
import logging
import sys

import aiohttp.web
from telegram.ext import ApplicationBuilder

import config
from src.api.auth import create_api_app
from src.bot.conversations import build_newalert_handler
from src.bot.handlers import register_handlers
from src.services.firebase_service import FirebaseService
from src.services.flight_checker import FlightChecker
from src.services.notification_service import NotificationService
from src.services.scheduler import PriceCheckScheduler

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)


async def run_api_server(bot_token: str, port: int) -> None:
    api_app = create_api_app(bot_token)
    runner = aiohttp.web.AppRunner(api_app)
    await runner.setup()
    site = aiohttp.web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    logger.info("API server listening on port %d", port)
    # Run forever alongside the bot
    await asyncio.Event().wait()


async def run_bot(
    firebase: FirebaseService,
    checker: FlightChecker,
) -> None:
    app = ApplicationBuilder().token(config.TELEGRAM_BOT_TOKEN).build()
    notifier = NotificationService(app.bot)
    scheduler = PriceCheckScheduler(firebase, checker, notifier)

    app.add_handler(build_newalert_handler(firebase))
    register_handlers(app, firebase, scheduler, notifier)

    scheduler.start()
    logger.info("Scheduler started.")

    async with app:
        await app.start()

        if config.WEBHOOK_URL:
            webhook_path = f"/webhook/{config.TELEGRAM_BOT_TOKEN}"
            webhook_url = f"{config.WEBHOOK_URL.rstrip('/')}{webhook_path}"
            logger.info("Starting webhook: %s", webhook_url)
            await app.updater.start_webhook(
                listen="0.0.0.0",
                port=config.PORT,
                url_path=webhook_path,
                webhook_url=webhook_url,
            )
        else:
            logger.info("Starting polling (local dev mode).")
            await app.updater.start_polling(drop_pending_updates=True)

        await asyncio.Event().wait()  # Run until cancelled

        if config.WEBHOOK_URL:
            await app.updater.stop()
        else:
            await app.updater.stop()
        await app.stop()


async def main() -> None:
    missing = [k for k in ("TELEGRAM_BOT_TOKEN", "SERPAPI_KEY") if not getattr(config, k)]
    if not config.FIREBASE_SERVICE_ACCOUNT_PATH and not config.FIREBASE_CREDENTIALS_JSON:
        missing.append("FIREBASE_SERVICE_ACCOUNT_PATH or FIREBASE_CREDENTIALS_JSON")
    if missing:
        logger.error("Missing required environment variables: %s", ", ".join(missing))
        sys.exit(1)

    firebase = FirebaseService(
        credentials_json=config.FIREBASE_CREDENTIALS_JSON,
        project_id=config.FIREBASE_PROJECT_ID,
        service_account_path=config.FIREBASE_SERVICE_ACCOUNT_PATH,
    )
    checker = FlightChecker(config.SERPAPI_KEY)

    await asyncio.gather(
        run_bot(firebase, checker),
        run_api_server(config.TELEGRAM_BOT_TOKEN, config.API_PORT),
    )


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Shutting down.")

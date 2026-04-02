"""
Minimal ASGI health-check endpoint so Render's health check passes.
python-telegram-bot's run_webhook uses aiohttp under the hood, so we
register a /health route on the same server via an ApplicationHandlerStop.
"""
from telegram.ext import TypeHandler
from telegram import Update


async def health_check_route(app):
    """Add a /health GET handler to the aiohttp web app used by PTB."""
    from aiohttp import web

    async def health(_request):
        return web.Response(text="ok")

    app.router.add_get("/health", health)

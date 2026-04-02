"""
Telegram Login Widget verification endpoint.
POST /api/auth/telegram
Body: { id, first_name, last_name, username, photo_url, auth_date, hash }
Returns: { firebase_token, user }
"""
import hashlib
import hmac
import json
import time
from typing import Optional

import firebase_admin.auth
from aiohttp import web


def _verify_telegram_auth(data: dict, bot_token: str) -> bool:
    """Verify the HMAC hash from Telegram Login Widget."""
    received_hash = data.get("hash", "")
    check_fields = {k: v for k, v in data.items() if k != "hash"}
    data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(check_fields.items()))
    secret_key = hashlib.sha256(bot_token.encode()).digest()
    expected_hash = hmac.new(secret_key, data_check_string.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected_hash, received_hash):
        return False
    # Auth data must not be older than 1 day
    auth_date = int(data.get("auth_date", 0))
    return (time.time() - auth_date) < 86400


def create_api_app(bot_token: str) -> web.Application:
    app = web.Application()

    async def health(_request: web.Request) -> web.Response:
        return web.Response(text="ok")

    async def telegram_auth(request: web.Request) -> web.Response:
        try:
            data = await request.json()
        except Exception:
            raise web.HTTPBadRequest(reason="Invalid JSON")

        if not _verify_telegram_auth(data, bot_token):
            raise web.HTTPUnauthorized(reason="Invalid Telegram auth data")

        user_id = str(data["id"])
        try:
            firebase_token = firebase_admin.auth.create_custom_token(
                uid=user_id,
                developer_claims={"telegram_id": int(data["id"])},
            )
        except Exception as e:
            raise web.HTTPInternalServerError(reason=f"Firebase token error: {e}")

        return web.json_response({
            "firebase_token": firebase_token.decode() if isinstance(firebase_token, bytes) else firebase_token,
            "user": {
                "id": data["id"],
                "first_name": data.get("first_name", ""),
                "last_name": data.get("last_name", ""),
                "username": data.get("username", ""),
                "photo_url": data.get("photo_url", ""),
            },
        })

    async def cors_middleware(app, handler):
        async def middleware(request):
            if request.method == "OPTIONS":
                return web.Response(headers={
                    "Access-Control-Allow-Origin": "*",
                    "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
                    "Access-Control-Allow-Headers": "Content-Type,Authorization",
                })
            response = await handler(request)
            response.headers["Access-Control-Allow-Origin"] = "*"
            return response
        return middleware

    app.middlewares.append(cors_middleware)
    app.router.add_get("/health", health)
    app.router.add_post("/api/auth/telegram", telegram_auth)
    return app

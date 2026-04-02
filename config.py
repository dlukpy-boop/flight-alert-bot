import os
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_BOT_USERNAME = os.getenv("TELEGRAM_BOT_USERNAME", "")  # without @, for dashboard widget
SERPAPI_KEY = os.getenv("SERPAPI_KEY", "")
# Local dev: path to serviceAccount.json file
FIREBASE_SERVICE_ACCOUNT_PATH = os.getenv("FIREBASE_SERVICE_ACCOUNT_PATH", "")
# Production (Render): inline JSON string
FIREBASE_CREDENTIALS_JSON = os.getenv("FIREBASE_CREDENTIALS_JSON", "")
FIREBASE_PROJECT_ID = os.getenv("FIREBASE_PROJECT_ID", "")
# Only treated as set if it's a real URL (not the placeholder from .env.example)
_webhook_raw = os.getenv("WEBHOOK_URL", "")
WEBHOOK_URL = _webhook_raw if (_webhook_raw and "your-app-name" not in _webhook_raw) else ""
PORT = int(os.getenv("PORT", "8443"))
API_PORT = int(os.getenv("API_PORT", "8080"))  # REST API for dashboard auth

# Schedule times in HKT (UTC+8): 08:00, 14:00, 20:00
SCHEDULE_HOURS = [8, 14, 20]
TIMEZONE = "Asia/Hong_Kong"

CABIN_CLASS_MAP = {
    "Economy": ("economy", 1),
    "Premium Economy": ("premium_economy", 2),
    "Business": ("business", 3),
    "First": ("first", 4),
}

STOPS_MAP = {
    "Non-stop only": 0,
    "1 stop or fewer": 1,
    "Any": 2,
}

CURRENCIES = ["HKD", "USD", "EUR", "GBP", "JPY"]

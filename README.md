# Flight Price Alert Bot

A Telegram bot that monitors flight prices via SerpApi (Google Flights) and alerts you when fares drop below your target.

## Features

- Monitor one-way or return flights with customisable filters
- Cabin class, max stops, adults, currency per alert
- Three notification modes: instant / daily / lowest-price-only
- Automatic price checks at **08:00, 14:00, 20:00 HKT**
- Manual `/check` at any time
- Pause / resume / delete individual alerts
- Firebase Firestore persistence
- Webhook-ready for Render.com deployment

## Commands

| Command | Description |
|---------|-------------|
| `/start` | Welcome message |
| `/newalert` | Create a new price alert (guided flow) |
| `/myalerts` | List all your alerts |
| `/check` | Manually trigger a price check |
| `/pause` | Pause or resume an alert |
| `/delete` | Delete an alert |
| `/help` | Show help |

## Setup

### 1. Prerequisites

- Python 3.12+
- A [Telegram Bot token](https://t.me/BotFather)
- A [SerpApi key](https://serpapi.com/)
- A Firebase project with Firestore enabled

### 2. Firebase

1. Go to Firebase Console → Project Settings → Service Accounts
2. Click **Generate new private key** → download the JSON
3. Minify it to a single line (e.g. `jq -c . < key.json`)
4. Paste the single-line JSON as `FIREBASE_CREDENTIALS_JSON`

In Firebase Console, enable Firestore and create these indexes:

```
Collection: alerts
  Field: user_id (ASC) + created_at (DESC)
  Field: active (ASC)
```

### 3. Environment variables

Copy `.env.example` to `.env` and fill in all values:

```bash
cp .env.example .env
```

### 4. Local development

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Leave WEBHOOK_URL empty in .env to use polling mode
python main.py
```

### 5. Deploy to Render

1. Push this repo to GitHub
2. In Render: **New → Web Service** → connect your repo
3. Render auto-detects `render.yaml`
4. Add environment variables in the Render dashboard (Settings → Environment):
   - `TELEGRAM_BOT_TOKEN`
   - `SERPAPI_KEY`
   - `FIREBASE_CREDENTIALS_JSON`
   - `FIREBASE_PROJECT_ID`
   - `WEBHOOK_URL` — set to your Render service URL (e.g. `https://flight-alert-bot.onrender.com`)
5. Deploy — Render will set `PORT` automatically

> **Note:** Render free-tier services spin down after inactivity. The scheduler is in-process, so use the paid plan (or an external cron) to guarantee the 3× daily checks.

## Project structure

```
flight-alert-bot/
├── main.py                          # Entry point
├── config.py                        # Env var loading
├── health.py                        # /health route for Render
├── requirements.txt
├── render.yaml
├── .env.example
└── src/
    ├── models/
    │   └── alert.py                 # FlightAlert dataclass
    ├── services/
    │   ├── firebase_service.py      # Firestore CRUD
    │   ├── flight_checker.py        # SerpApi queries
    │   ├── notification_service.py  # Telegram notifications
    │   └── scheduler.py             # APScheduler + check logic
    └── bot/
        ├── conversations.py         # /newalert multi-step flow
        ├── handlers.py              # All other commands + callbacks
        └── keyboards.py             # InlineKeyboard builders
```

## Alert lifecycle

```
/newalert → Firestore (active=true)
     ↓
Scheduler (3× daily) or /check
     ↓
SerpApi Google Flights query
     ↓
price ≤ target? → notification_frequency check → Telegram message
     ↓
Update last_checked / lowest_seen_price / last_notified
```

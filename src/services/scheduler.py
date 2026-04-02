import logging
from datetime import datetime, timezone, timedelta, date
from typing import Optional

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from config import SCHEDULE_HOURS, TIMEZONE
from src.models.alert import FlightAlert
from src.services.firebase_service import FirebaseService
from src.services.flight_checker import FlightChecker
from src.services.notification_service import NotificationService

logger = logging.getLogger(__name__)


class PriceCheckScheduler:
    def __init__(self, firebase: FirebaseService, checker: FlightChecker, notifier: NotificationService):
        self.firebase = firebase
        self.checker = checker
        self.notifier = notifier
        self.scheduler = AsyncIOScheduler(timezone=TIMEZONE)

    def start(self) -> None:
        hours = ",".join(str(h) for h in SCHEDULE_HOURS)
        self.scheduler.add_job(
            self.run_all_checks,
            CronTrigger(hour=hours, minute=0, timezone=TIMEZONE),
            id="price_check",
            replace_existing=True,
        )
        self.scheduler.start()
        logger.info("Scheduler started. Checks at hours %s %s", hours, TIMEZONE)

    def shutdown(self) -> None:
        self.scheduler.shutdown(wait=False)

    async def run_all_checks(self) -> int:
        alerts = self.firebase.get_active_alerts()
        logger.info("Running scheduled check for %d active alerts", len(alerts))
        total_notified = 0
        for alert in alerts:
            if self._is_expired(alert):
                self.firebase.toggle_alert(alert.alert_id, False)
                logger.info("Auto-deactivated expired alert %s", alert.alert_id)
                continue
            if await self.check_single_alert(alert):
                total_notified += 1
        return total_notified

    async def run_user_checks(self, user_id: int) -> "tuple[int, int]":
        alerts = [a for a in self.firebase.get_user_alerts(user_id) if a.active]
        checked, notified = 0, 0
        for alert in alerts:
            checked += 1
            if await self.check_single_alert(alert):
                notified += 1
        return checked, notified

    async def check_single_alert(self, alert: FlightAlert) -> bool:
        current_price, best_date, _ = await self.checker.get_cheapest_across_dates(alert)

        new_lowest = alert.lowest_seen_price
        if current_price is not None and (new_lowest is None or current_price < new_lowest):
            new_lowest = current_price

        if current_price is None or current_price > alert.target_price:
            self.firebase.record_check(alert.alert_id, current_price, best_date, False, new_lowest)
            return False

        if self._should_notify(alert, current_price, new_lowest):
            sent = await self.notifier.send_price_alert(alert, current_price, best_date)
            self.firebase.record_check(alert.alert_id, current_price, best_date, sent, new_lowest)
            return sent

        self.firebase.record_check(alert.alert_id, current_price, best_date, False, new_lowest)
        return False

    def _is_expired(self, alert: FlightAlert) -> bool:
        today = date.today()
        mode = alert.date_mode

        if mode == "specific":
            if not alert.outbound_date:
                return True
            try:
                return datetime.strptime(alert.outbound_date, "%Y-%m-%d").date() < today
            except ValueError:
                return True

        if mode == "whole_month":
            if not alert.flex_month:
                return True
            try:
                year, month = map(int, alert.flex_month.split("-"))
                import calendar
                _, last_day = calendar.monthrange(year, month)
                return date(year, month, last_day) < today
            except (ValueError, AttributeError):
                return True

        if mode == "weekends":
            if not alert.flex_range_end:
                return True
            try:
                return datetime.strptime(alert.flex_range_end, "%Y-%m-%d").date() < today
            except ValueError:
                return True

        if mode == "flexible":
            if not alert.flex_center_date:
                return True
            try:
                center = datetime.strptime(alert.flex_center_date, "%Y-%m-%d").date()
                return (center + timedelta(days=3)) < today
            except ValueError:
                return True

        return False

    def _should_notify(self, alert: FlightAlert, current_price: float, new_lowest: Optional[float]) -> bool:
        freq = alert.notification_frequency
        if freq == "instant":
            return True
        if freq == "daily":
            if alert.last_notified is None:
                return True
            last = alert.last_notified
            if hasattr(last, "timestamp"):
                last_dt = datetime.fromtimestamp(last.timestamp(), tz=timezone.utc)
            else:
                last_dt = last.replace(tzinfo=timezone.utc) if last.tzinfo is None else last
            return datetime.now(timezone.utc) - last_dt >= timedelta(hours=24)
        if freq == "lowest_only":
            if alert.last_notified_price is None:
                return True
            return current_price < alert.last_notified_price
        return True

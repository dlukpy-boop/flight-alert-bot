import calendar
import logging
from datetime import date, datetime, timedelta
from typing import List, Optional, Tuple

import aiohttp

from src.models.alert import FlightAlert

logger = logging.getLogger(__name__)

SERPAPI_URL = "https://serpapi.com/search.json"


class FlightChecker:
    def __init__(self, api_key: str):
        self.api_key = api_key

    # ── Public API ────────────────────────────────────────────────────────────

    async def get_cheapest_across_dates(
        self, alert: FlightAlert
    ) -> Tuple[Optional[float], Optional[str], Optional[str]]:
        """
        Expands the alert's date mode into candidate dates, queries each one,
        and returns (lowest_price, best_date_str, deeplink) or (None, None, None).
        """
        dates = self.get_dates_to_check(alert)
        if not dates:
            logger.info("No candidate dates for alert %s", alert.alert_id)
            return None, None, None

        lowest_price: Optional[float] = None
        best_date: Optional[str] = None
        best_link: Optional[str] = None

        for d in dates:
            price, link = await self._query_single_date(alert, d)
            if price is not None and (lowest_price is None or price < lowest_price):
                lowest_price = price
                best_date = d
                best_link = link

        if lowest_price is not None:
            logger.info(
                "Cheapest for alert %s (%s->%s): %s %.2f on %s",
                alert.alert_id, alert.origin, alert.destination,
                alert.currency, lowest_price, best_date,
            )
        return lowest_price, best_date, best_link

    def get_dates_to_check(self, alert: FlightAlert) -> List[str]:
        """Return a list of YYYY-MM-DD strings to query for this alert."""
        today = date.today()

        if alert.date_mode == "specific":
            if alert.outbound_date:
                d = _parse_date(alert.outbound_date)
                return [alert.outbound_date] if d and d >= today else []
            return []

        if alert.date_mode == "whole_month":
            if not alert.flex_month:
                return []
            try:
                year, month = map(int, alert.flex_month.split("-"))
            except ValueError:
                return []
            _, days_in_month = calendar.monthrange(year, month)
            result = []
            for day in range(1, days_in_month + 1):
                d = date(year, month, day)
                if d >= today:
                    result.append(d.strftime("%Y-%m-%d"))
            return result

        if alert.date_mode == "weekends":
            start = _parse_date(alert.flex_range_start)
            end = _parse_date(alert.flex_range_end)
            if not start or not end:
                return []
            result = []
            current = max(start, today)
            while current <= end:
                if current.weekday() in (5, 6):  # Sat=5, Sun=6
                    result.append(current.strftime("%Y-%m-%d"))
                current += timedelta(days=1)
            return result

        if alert.date_mode == "flexible":
            center = _parse_date(alert.flex_center_date)
            if not center:
                return []
            result = []
            for delta in range(-3, 4):  # -3 to +3 inclusive
                d = center + timedelta(days=delta)
                if d >= today:
                    result.append(d.strftime("%Y-%m-%d"))
            return result

        return []

    # ── Internal helpers ──────────────────────────────────────────────────────

    async def _query_single_date(
        self, alert: FlightAlert, outbound_date: str
    ) -> Tuple[Optional[float], Optional[str]]:
        """Query SerpApi for a specific outbound date. Returns (price, deeplink)."""
        params = self._build_params(alert, outbound_date)
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    SERPAPI_URL, params=params, timeout=aiohttp.ClientTimeout(total=30)
                ) as resp:
                    if resp.status != 200:
                        body = await resp.text()
                        logger.error("SerpApi error %d: %s", resp.status, body[:200])
                        return None, None
                    data = await resp.json()
        except aiohttp.ClientError as e:
            logger.error("HTTP error querying SerpApi: %s", e)
            return None, None

        if "error" in data:
            logger.error("SerpApi returned error: %s", data["error"])
            return None, None

        return self._extract_lowest(data, alert, outbound_date)

    def _build_params(self, alert: FlightAlert, outbound_date: str) -> dict:
        params = {
            "engine": "google_flights",
            "api_key": self.api_key,
            "departure_id": alert.origin,
            "arrival_id": alert.destination,
            "outbound_date": outbound_date,
            "type": "1" if alert.trip_type == "return" else "2",
            "travel_class": str(alert.cabin_class_api),
            "adults": str(alert.adults),
            "currency": alert.currency,
            "hl": "en",
        }
        if alert.return_date:
            params["return_date"] = alert.return_date
        if alert.max_stops == 0:
            params["stops"] = "1"  # SerpApi: 1=nonstop only
        elif alert.max_stops == 1:
            params["stops"] = "2"  # SerpApi: 2=1 stop or fewer
        return params

    def _extract_lowest(
        self, data: dict, alert: FlightAlert, outbound_date: str
    ) -> Tuple[Optional[float], Optional[str]]:
        all_options = data.get("best_flights", []) + data.get("other_flights", [])
        if not all_options:
            logger.debug("No flights for %s->%s on %s", alert.origin, alert.destination, outbound_date)
            return None, None

        lowest_price: Optional[float] = None
        deeplink: Optional[str] = None

        for option in all_options:
            price = option.get("price")
            if price is None:
                continue
            try:
                price = float(price)
            except (ValueError, TypeError):
                continue

            # Client-side stops filter
            if alert.max_stops < 2:
                if len(option.get("layovers", [])) > alert.max_stops:
                    continue

            if lowest_price is None or price < lowest_price:
                lowest_price = price
                deeplink = option.get("booking_token") or option.get("departure_token")

        return lowest_price, deeplink


def _parse_date(date_str: Optional[str]) -> Optional[date]:
    if not date_str:
        return None
    try:
        return datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        return None

from dataclasses import dataclass
from typing import Optional
from datetime import datetime


@dataclass
class FlightAlert:
    user_id: int
    chat_id: int
    origin: str              # IATA code e.g. "HKG"
    destination: str         # IATA code e.g. "LHR"
    trip_type: str           # "one_way" | "return"
    target_price: float
    cabin_class: str         # "economy" | "premium_economy" | "business" | "first"
    cabin_class_api: int     # 1-4 for SerpApi
    max_stops: int           # 0=non-stop, 1=1 stop, 2=any
    adults: int
    currency: str
    notification_frequency: str  # "instant" | "daily" | "lowest_only"

    # Date mode
    date_mode: str = "specific"          # "specific" | "whole_month" | "weekends" | "flexible"
    outbound_date: Optional[str] = None  # YYYY-MM-DD (specific mode only)
    flex_month: Optional[str] = None     # YYYY-MM  (whole_month mode)
    flex_range_start: Optional[str] = None  # YYYY-MM-DD (weekends mode)
    flex_range_end: Optional[str] = None    # YYYY-MM-DD (weekends mode)
    flex_center_date: Optional[str] = None  # YYYY-MM-DD (flexible ±3 days mode)

    return_date: Optional[str] = None
    active: bool = True
    alert_id: Optional[str] = None
    username: Optional[str] = None
    created_at: Optional[datetime] = None
    last_checked: Optional[datetime] = None
    lowest_seen_price: Optional[float] = None
    last_notified: Optional[datetime] = None
    last_notified_price: Optional[float] = None
    best_outbound_date: Optional[str] = None  # cheapest date found on last check

    def to_dict(self) -> dict:
        return {
            "user_id": self.user_id,
            "chat_id": self.chat_id,
            "origin": self.origin,
            "destination": self.destination,
            "trip_type": self.trip_type,
            "target_price": self.target_price,
            "cabin_class": self.cabin_class,
            "cabin_class_api": self.cabin_class_api,
            "max_stops": self.max_stops,
            "adults": self.adults,
            "currency": self.currency,
            "notification_frequency": self.notification_frequency,
            "date_mode": self.date_mode,
            "outbound_date": self.outbound_date,
            "flex_month": self.flex_month,
            "flex_range_start": self.flex_range_start,
            "flex_range_end": self.flex_range_end,
            "flex_center_date": self.flex_center_date,
            "return_date": self.return_date,
            "active": self.active,
            "username": self.username,
            "created_at": self.created_at or datetime.utcnow(),
            "last_checked": self.last_checked,
            "lowest_seen_price": self.lowest_seen_price,
            "last_notified": self.last_notified,
            "last_notified_price": self.last_notified_price,
            "best_outbound_date": self.best_outbound_date,
        }

    @classmethod
    def from_dict(cls, data: dict, alert_id: str) -> "FlightAlert":
        def _dt(val):
            if val is None:
                return None
            if hasattr(val, "timestamp"):  # Firestore Timestamp
                return val
            return val

        return cls(
            alert_id=alert_id,
            user_id=data["user_id"],
            chat_id=data["chat_id"],
            origin=data["origin"],
            destination=data["destination"],
            trip_type=data["trip_type"],
            target_price=float(data["target_price"]),
            cabin_class=data["cabin_class"],
            cabin_class_api=int(data.get("cabin_class_api", 1)),
            max_stops=int(data["max_stops"]),
            adults=int(data["adults"]),
            currency=data["currency"],
            notification_frequency=data["notification_frequency"],
            date_mode=data.get("date_mode", "specific"),
            outbound_date=data.get("outbound_date"),
            flex_month=data.get("flex_month"),
            flex_range_start=data.get("flex_range_start"),
            flex_range_end=data.get("flex_range_end"),
            flex_center_date=data.get("flex_center_date"),
            return_date=data.get("return_date"),
            active=data.get("active", True),
            username=data.get("username"),
            created_at=_dt(data.get("created_at")),
            last_checked=_dt(data.get("last_checked")),
            lowest_seen_price=data.get("lowest_seen_price"),
            last_notified=_dt(data.get("last_notified")),
            last_notified_price=data.get("last_notified_price"),
            best_outbound_date=data.get("best_outbound_date"),
        )

    def route_label(self) -> str:
        if self.trip_type == "return":
            return f"{self.origin} ↔ {self.destination}"
        return f"{self.origin} → {self.destination}"

    def date_label(self) -> str:
        """Human-readable description of the date search window."""
        if self.date_mode == "specific":
            s = self.outbound_date or "?"
            if self.return_date:
                s += f" / {self.return_date}"
            return s
        if self.date_mode == "whole_month":
            try:
                from datetime import datetime as dt
                d = dt.strptime(self.flex_month, "%Y-%m")
                s = d.strftime("%B %Y")
            except Exception:
                s = self.flex_month or "?"
            if self.return_date:
                s += f" (return {self.return_date})"
            return s
        if self.date_mode == "weekends":
            s = f"Weekends {self.flex_range_start} – {self.flex_range_end}"
            if self.return_date:
                s += f" (return {self.return_date})"
            return s
        if self.date_mode == "flexible":
            s = f"±3 days around {self.flex_center_date}"
            if self.return_date:
                s += f" (return {self.return_date})"
            return s
        return "?"

    def short_summary(self) -> str:
        stops_label = {0: "Non-stop", 1: "≤1 stop", 2: "Any stops"}[self.max_stops]
        cabin_label = self.cabin_class.replace("_", " ").title()
        return (
            f"{self.route_label()} | {self.date_label()}\n"
            f"{cabin_label} | {stops_label} | {self.adults} adult(s)\n"
            f"Target: {self.currency} {self.target_price:,.0f}"
        )

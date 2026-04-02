import json
import logging
from datetime import datetime
from typing import List, Optional

import firebase_admin
from firebase_admin import credentials, firestore

from src.models.alert import FlightAlert

logger = logging.getLogger(__name__)

COLLECTION = "alerts"


class FirebaseService:
    def __init__(self, credentials_json: str = "", project_id: str = "", service_account_path: str = ""):
        if not firebase_admin._apps:
            if service_account_path:
                cred = credentials.Certificate(service_account_path)
            elif credentials_json:
                cred = credentials.Certificate(json.loads(credentials_json))
            else:
                raise ValueError("Either FIREBASE_SERVICE_ACCOUNT_PATH or FIREBASE_CREDENTIALS_JSON must be set")
            init_kwargs = {"projectId": project_id} if project_id else {}
            firebase_admin.initialize_app(cred, init_kwargs)
        self.db = firestore.client()

    def create_alert(self, alert: FlightAlert) -> str:
        doc_ref = self.db.collection(COLLECTION).document()
        alert.alert_id = doc_ref.id
        doc_ref.set(alert.to_dict())
        logger.info("Created alert %s for user %s", alert.alert_id, alert.user_id)
        return doc_ref.id

    def get_alert(self, alert_id: str) -> Optional[FlightAlert]:
        doc = self.db.collection(COLLECTION).document(alert_id).get()
        if not doc.exists:
            return None
        return FlightAlert.from_dict(doc.to_dict(), doc.id)

    def get_user_alerts(self, user_id: int) -> List[FlightAlert]:
        docs = (
            self.db.collection(COLLECTION)
            .where("user_id", "==", user_id)
            .order_by("created_at", direction=firestore.Query.DESCENDING)
            .stream()
        )
        return [FlightAlert.from_dict(d.to_dict(), d.id) for d in docs]

    def get_active_alerts(self) -> List[FlightAlert]:
        docs = self.db.collection(COLLECTION).where("active", "==", True).stream()
        return [FlightAlert.from_dict(d.to_dict(), d.id) for d in docs]

    def update_alert(self, alert_id: str, updates: dict) -> None:
        self.db.collection(COLLECTION).document(alert_id).update(updates)

    def toggle_alert(self, alert_id: str, active: bool) -> None:
        self.update_alert(alert_id, {"active": active})

    def delete_alert(self, alert_id: str) -> None:
        self.db.collection(COLLECTION).document(alert_id).delete()

    def record_check(
        self,
        alert_id: str,
        current_price: Optional[float],
        best_date: Optional[str],
        notified: bool,
        lowest_seen: Optional[float],
    ) -> None:
        updates: dict = {"last_checked": datetime.utcnow()}
        if lowest_seen is not None:
            updates["lowest_seen_price"] = lowest_seen
        if best_date is not None:
            updates["best_outbound_date"] = best_date
        if notified and current_price is not None:
            updates["last_notified"] = datetime.utcnow()
            updates["last_notified_price"] = current_price
        self.update_alert(alert_id, updates)

        # Record price history entry for charting
        if current_price is not None:
            self.db.collection(COLLECTION).document(alert_id).collection("price_history").add({
                "price": current_price,
                "best_date": best_date,
                "checked_at": datetime.utcnow(),
            })

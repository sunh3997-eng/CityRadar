"""
Web Push Notification service using VAPID.

Requires:
    pip install pywebpush

Generate VAPID keys once:
    python -c "from py_vapid import Vapid; v=Vapid(); v.generate_keys(); print(v.private_pem().decode()); print(v.public_key.public_bytes_raw().hex())"

Or use the /api/push/vapid-public-key endpoint to expose the public key to the frontend.
"""

import json
import logging
from typing import Optional

from sqlalchemy.orm import Session

from ..config import settings
from ..models import PushSubscription
from ..schemas import EventResponse

logger = logging.getLogger(__name__)

SEVERITY_ORDER = {"low": 0, "medium": 1, "high": 2, "critical": 3}


def _send_one(subscription: PushSubscription, payload: dict) -> bool:
    """Send a single push notification. Returns True on success."""
    try:
        from pywebpush import webpush, WebPushException  # type: ignore

        webpush(
            subscription_info={
                "endpoint": subscription.endpoint,
                "keys": {
                    "p256dh": subscription.p256dh,
                    "auth":   subscription.auth,
                },
            },
            data=json.dumps(payload),
            vapid_private_key=settings.VAPID_PRIVATE_KEY,
            vapid_claims={"sub": f"mailto:{settings.VAPID_CLAIMS_EMAIL}"},
        )
        return True
    except Exception as exc:  # noqa: BLE001
        logger.warning("Push failed for %s: %s", subscription.endpoint[:40], exc)
        return False


def _passes_filter(subscription: PushSubscription, event: EventResponse) -> bool:
    """Check if this subscriber's filters allow this event."""
    if subscription.filter_types:
        allowed = [t.strip() for t in subscription.filter_types.split(",")]
        if event.event_type not in allowed:
            return False
    if subscription.filter_min_severity:
        min_level = SEVERITY_ORDER.get(subscription.filter_min_severity, 0)
        event_level = SEVERITY_ORDER.get(event.severity, 0)
        if event_level < min_level:
            return False
    return True


def broadcast_push(db: Session, event: EventResponse) -> int:
    """
    Send push notifications for a new event to all matching subscribers.
    Returns the number of successful sends.
    """
    if not settings.VAPID_PRIVATE_KEY:
        logger.debug("VAPID keys not configured — skipping push notifications.")
        return 0

    subscriptions = db.query(PushSubscription).all()
    payload = {
        "title": f"[{event.severity.upper()}] {event.event_type.title()} Alert",
        "body":  event.description or event.raw_transcript[:100],
        "event_id": event.id,
        "lat": event.latitude,
        "lon": event.longitude,
    }

    sent = 0
    for sub in subscriptions:
        if _passes_filter(sub, event):
            if _send_one(sub, payload):
                sent += 1
    return sent

"""
Web Push subscription management endpoints.

POST /api/push/subscribe      — register a browser push subscription
DELETE /api/push/unsubscribe  — remove a subscription
GET  /api/push/vapid-public-key — return the VAPID public key for the frontend
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..models import PushSubscription
from ..schemas import PushSubscriptionCreate, PushSubscriptionResponse

router = APIRouter(prefix="/api/push", tags=["push"])


@router.get("/vapid-public-key")
def get_vapid_public_key():
    if not settings.VAPID_PUBLIC_KEY:
        raise HTTPException(status_code=503, detail="VAPID keys not configured")
    return {"publicKey": settings.VAPID_PUBLIC_KEY}


@router.post("/subscribe", response_model=PushSubscriptionResponse, status_code=201)
def subscribe(payload: PushSubscriptionCreate, db: Session = Depends(get_db)):
    existing = db.query(PushSubscription).filter(
        PushSubscription.endpoint == payload.endpoint
    ).first()
    if existing:
        return existing  # idempotent re-subscribe

    sub = PushSubscription(
        endpoint=payload.endpoint,
        p256dh=payload.keys["p256dh"],
        auth=payload.keys["auth"],
        filter_types=payload.filter_types,
        filter_min_severity=payload.filter_min_severity,
    )
    db.add(sub)
    db.commit()
    db.refresh(sub)
    return sub


@router.delete("/unsubscribe", status_code=204)
def unsubscribe(endpoint: str, db: Session = Depends(get_db)):
    sub = db.query(PushSubscription).filter(
        PushSubscription.endpoint == endpoint
    ).first()
    if sub:
        db.delete(sub)
        db.commit()

from datetime import datetime
from typing import Optional, Any
from pydantic import BaseModel


# ── Event ──────────────────────────────────────────────────────────────────

class EventBase(BaseModel):
    event_type: str
    severity: str
    address: Optional[str] = None
    description: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    raw_transcript: str
    source_frequency: Optional[str] = None
    confidence: float = 1.0
    is_active: bool = True
    extra: Optional[Any] = None


class EventCreate(EventBase):
    pass


class EventResponse(EventBase):
    id: int
    timestamp: datetime

    class Config:
        from_attributes = True


# ── WebSocket message ───────────────────────────────────────────────────────

class WSMessage(BaseModel):
    type: str          # "new_event" | "event_update" | "ping"
    payload: Optional[Any] = None


# ── Push subscription ───────────────────────────────────────────────────────

class PushSubscriptionCreate(BaseModel):
    endpoint: str
    keys: dict  # {"p256dh": "...", "auth": "..."}
    filter_types: Optional[str] = None
    filter_min_severity: Optional[str] = None


class PushSubscriptionResponse(BaseModel):
    id: int
    endpoint: str
    created_at: datetime

    class Config:
        from_attributes = True


# ── Query filters ───────────────────────────────────────────────────────────

SEVERITY_ORDER = {"low": 0, "medium": 1, "high": 2, "critical": 3}

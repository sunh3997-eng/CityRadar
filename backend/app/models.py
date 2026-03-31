from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, Text, Boolean, JSON
from .database import Base


class Event(Base):
    """A public-safety event extracted from a radio broadcast."""
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, index=True)
    # Raw transcript from Whisper
    raw_transcript = Column(Text, nullable=False)
    # LLM-extracted fields
    event_type = Column(String(64), nullable=False)   # fire | medical | police | accident | other
    severity = Column(String(16), nullable=False)     # low | medium | high | critical
    address = Column(String(256), nullable=True)
    description = Column(Text, nullable=True)
    # Geocoded coordinates (may be null if geocoding failed)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    # Metadata
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    source_frequency = Column(String(32), nullable=True)  # radio frequency
    confidence = Column(Float, default=1.0)               # LLM extraction confidence 0-1
    is_active = Column(Boolean, default=True)             # cleared events become False
    extra = Column(JSON, nullable=True)                   # any additional LLM fields


class PushSubscription(Base):
    """Browser Web Push subscription endpoint."""
    __tablename__ = "push_subscriptions"

    id = Column(Integer, primary_key=True, index=True)
    endpoint = Column(Text, unique=True, nullable=False)
    p256dh = Column(Text, nullable=False)
    auth = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    # Optional: filter preferences stored as comma-separated types
    filter_types = Column(String(256), nullable=True)
    filter_min_severity = Column(String(16), nullable=True)

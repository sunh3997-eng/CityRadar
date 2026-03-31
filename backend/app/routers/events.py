"""
REST endpoints for events.

GET  /api/events          — list with optional filters
GET  /api/events/{id}     — single event
POST /api/events          — create (used internally; also exposed for testing)
PUT  /api/events/{id}     — update (e.g., mark as inactive)
DELETE /api/events/{id}   — delete
"""

from datetime import datetime, timedelta
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Event
from ..schemas import EventCreate, EventResponse

router = APIRouter(prefix="/api/events", tags=["events"])


def _apply_filters(query, event_type, severity, active_only, since):
    if event_type:
        query = query.filter(Event.event_type == event_type)
    if severity:
        query = query.filter(Event.severity == severity)
    if active_only:
        query = query.filter(Event.is_active == True)  # noqa: E712
    if since:
        query = query.filter(Event.timestamp >= since)
    return query


@router.get("/", response_model=List[EventResponse])
def list_events(
    event_type: Optional[str] = Query(None, description="fire|medical|police|accident|other"),
    severity:   Optional[str] = Query(None, description="low|medium|high|critical"),
    active_only: bool = Query(True,  description="Return only active (uncleared) events"),
    hours:      int   = Query(24,   description="Events within last N hours (0=all)"),
    limit:      int   = Query(100,  ge=1, le=500),
    offset:     int   = Query(0,    ge=0),
    db: Session = Depends(get_db),
):
    since = datetime.utcnow() - timedelta(hours=hours) if hours > 0 else None
    q = db.query(Event)
    q = _apply_filters(q, event_type, severity, active_only, since)
    total = q.count()
    events = q.order_by(Event.timestamp.desc()).offset(offset).limit(limit).all()
    return events


@router.get("/stats")
def event_stats(db: Session = Depends(get_db)):
    """Return aggregate counts for dashboard cards."""
    from sqlalchemy import func
    rows = (
        db.query(Event.event_type, Event.severity, func.count(Event.id))
        .filter(Event.is_active == True)  # noqa: E712
        .filter(Event.timestamp >= datetime.utcnow() - timedelta(hours=24))
        .group_by(Event.event_type, Event.severity)
        .all()
    )
    result = {}
    for et, sev, cnt in rows:
        result.setdefault(et, {})[sev] = cnt
    return result


@router.get("/{event_id}", response_model=EventResponse)
def get_event(event_id: int, db: Session = Depends(get_db)):
    ev = db.query(Event).filter(Event.id == event_id).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Event not found")
    return ev


@router.post("/", response_model=EventResponse, status_code=201)
def create_event(payload: EventCreate, db: Session = Depends(get_db)):
    ev = Event(**payload.model_dump())
    db.add(ev)
    db.commit()
    db.refresh(ev)
    return ev


@router.put("/{event_id}", response_model=EventResponse)
def update_event(event_id: int, payload: EventCreate, db: Session = Depends(get_db)):
    ev = db.query(Event).filter(Event.id == event_id).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Event not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(ev, field, value)
    db.commit()
    db.refresh(ev)
    return ev


@router.patch("/{event_id}/clear", response_model=EventResponse)
def clear_event(event_id: int, db: Session = Depends(get_db)):
    """Mark an event as cleared (inactive)."""
    ev = db.query(Event).filter(Event.id == event_id).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Event not found")
    ev.is_active = False
    db.commit()
    db.refresh(ev)
    return ev


@router.delete("/{event_id}", status_code=204)
def delete_event(event_id: int, db: Session = Depends(get_db)):
    ev = db.query(Event).filter(Event.id == event_id).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Event not found")
    db.delete(ev)
    db.commit()

"""
CityRadar — FastAPI application entry point.

Startup sequence:
1. Initialize SQLite database
2. Start the SDR simulator background task
3. Each simulated broadcast → Whisper transcript → LLM extraction → DB insert → WS broadcast → Push notification
"""

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .database import init_db, SessionLocal
from .models import Event
from .schemas import EventResponse
from .routers import events as events_router
from .routers import websocket as ws_router
from .routers import push as push_router
from .routers.websocket import manager
from .services.sdr_simulator import sdr_simulator_loop
from .services.transcription import transcribe_mock
from .services.event_extractor import extract_event
from .services.push_notification import broadcast_push

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s — %(message)s")
logger = logging.getLogger(__name__)


async def process_broadcast(simulator_meta: dict):
    """
    Full pipeline: simulated SDR data → transcript → event → DB → WebSocket + Push.
    In production, replace the transcript source with real Whisper output.
    """
    transcript = transcribe_mock(simulator_meta["transcript"])
    event_create = extract_event(transcript, simulator_meta=simulator_meta)

    db = SessionLocal()
    try:
        ev = Event(**event_create.model_dump())
        db.add(ev)
        db.commit()
        db.refresh(ev)

        event_resp = EventResponse.model_validate(ev)
        await manager.broadcast({"type": "new_event", "payload": event_resp.model_dump()})

        # Push notifications are I/O-bound; run in a thread pool to not block the event loop
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, broadcast_push, db, event_resp)

        logger.info(
            "New event #%d [%s/%s] — %s",
            ev.id, ev.event_type, ev.severity, ev.address or "unknown location",
        )
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    logger.info("Database initialized.")

    if settings.USE_MOCK_SDR:
        task = asyncio.create_task(sdr_simulator_loop(process_broadcast))
        logger.info(
            "SDR simulator started (interval=%.1fs).", settings.MOCK_EVENT_INTERVAL
        )
    else:
        task = None
        logger.info("Real SDR mode — waiting for rtl_fm input.")

    yield

    if task:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass


app = FastAPI(
    title="CityRadar API",
    description="Real-time public safety radio event extraction and map broadcasting",
    version="1.0.0",
    lifespan=lifespan,
)

# ── CORS ─────────────────────────────────────────────────────────────────────
origins = [o.strip() for o in settings.CORS_ORIGINS.split(",")]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ──────────────────────────────────────────────────────────────────
app.include_router(events_router.router)
app.include_router(ws_router.router)
app.include_router(push_router.router)


@app.get("/health")
def health():
    return {
        "status": "ok",
        "ws_clients": manager.connection_count,
        "mock_sdr": settings.USE_MOCK_SDR,
        "llm_provider": settings.LLM_PROVIDER,
    }

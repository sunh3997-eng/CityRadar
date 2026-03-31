# CityRadar 📡

> **Real-Time City Safety Broadcast App** — AI transcribes public-safety radio (P25/analog), extracts structured events, and pushes live map annotations to your phone.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│  SDR Hardware (rtl-sdr dongle)   ←→   SDR Simulator (MVP mock)  │
│         rtl_fm → sox → WAV                                      │
└────────────────────┬────────────────────────────────────────────┘
                     │ audio stream
                     ▼
         ┌───────────────────────┐
         │  Whisper Transcription │  (local model or mock)
         └───────────┬───────────┘
                     │ plain text
                     ▼
         ┌───────────────────────┐
         │  LLM Event Extractor   │  GPT-4o-mini / Claude / mock
         │  → type, severity,    │
         │    address, description│
         └───────────┬───────────┘
                     │ EventCreate
                     ▼
┌──────────────────────────────────────────────────────────────────┐
│                    FastAPI Backend                                │
│  ┌──────────┐  ┌────────────┐  ┌───────────────┐                │
│  │ SQLite DB │  │ REST /api/ │  │  WebSocket /ws │               │
│  └──────────┘  └────────────┘  └───────────────┘                │
│                                 ┌───────────────┐                │
│                                 │  Web Push      │               │
│                                 └───────────────┘                │
└──────────────────────────────────────────────────────────────────┘
                     │ WS + REST
                     ▼
┌──────────────────────────────────────────────────────────────────┐
│                    React Frontend (Vite)                          │
│  ┌─────────────────────┐   ┌───────────────────────────────────┐ │
│  │  Event Sidebar       │   │   MapBox GL JS                    │ │
│  │  • Filter by type    │   │   • Color-coded severity markers  │ │
│  │  • Filter by severity│   │   • Click-to-expand popups        │ │
│  │  • Mark as cleared   │   │   • Auto-zoom to new events       │ │
│  └─────────────────────┘   └───────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────────┘
```

---

## Quick Start (Mock / Demo Mode)

```bash
# 1. Clone
git clone <repo-url> CityRadar && cd CityRadar

# 2. Configure
cp .env.example .env
# Edit .env: add VITE_MAPBOX_TOKEN (free at mapbox.com)

# 3. Start with Docker Compose
docker compose up --build

# Frontend → http://localhost:80
# API docs → http://localhost:8000/docs
```

### Local development (no Docker)

```bash
# Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example .env   # set VITE_MAPBOX_TOKEN in backend/.env too
uvicorn app.main:app --reload --port 8000

# Frontend (new terminal)
cd frontend
npm install
cp ../.env.example .env   # VITE_MAPBOX_TOKEN must be set here
npm run dev
# → http://localhost:5173
```

---

## Enabling Real Components

### Real SDR (rtl-sdr dongle)

```bash
# Install rtl-sdr tools
brew install rtl-sdr          # macOS
sudo apt install rtl-sdr sox  # Ubuntu/Debian

# In .env
USE_MOCK_SDR=false
SDR_FREQUENCY=460600000       # your local dispatch frequency

# Update backend/app/main.py: replace sdr_simulator_loop with
# a subprocess that runs rtl_fm and pipes WAV to transcribe_audio()
```

### Real Whisper Transcription

```bash
# Install (requires ~2 GB for 'base', more for larger models)
pip install openai-whisper torch

# In .env
USE_MOCK_TRANSCRIPTION=false
WHISPER_MODEL=base   # tiny | base | small | medium | large
```

### LLM Event Extraction

```bash
# OpenAI
LLM_PROVIDER=openai
LLM_MODEL=gpt-4o-mini
OPENAI_API_KEY=sk-...

# Anthropic Claude
LLM_PROVIDER=anthropic
ANTHROPIC_API_KEY=sk-ant-...
```

### Web Push Notifications

```bash
# Generate VAPID keys
pip install py-vapid
python -c "
from py_vapid import Vapid
v = Vapid()
v.generate_keys()
print('VAPID_PRIVATE_KEY=' + v.private_pem().decode().strip().replace('\n','\\\\n'))
print('VAPID_PUBLIC_KEY=' + v.public_key.public_bytes_raw().hex())
"
# Add the two keys to .env
```

---

## API Reference

### Events

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/events/` | List events (filterable) |
| `GET` | `/api/events/stats` | Counts by type x severity |
| `GET` | `/api/events/{id}` | Single event |
| `POST` | `/api/events/` | Create event (testing) |
| `PATCH` | `/api/events/{id}/clear` | Mark as cleared |
| `DELETE` | `/api/events/{id}` | Delete event |

**Query params for `GET /api/events/`:**
- `event_type` — `fire` | `medical` | `police` | `accident` | `other`
- `severity` — `low` | `medium` | `high` | `critical`
- `active_only` — `true` / `false` (default `true`)
- `hours` — events within last N hours (default `24`, `0` = all)
- `limit` / `offset` — pagination

### WebSocket

```
ws://localhost:8000/ws
```

Messages received:
```json
{ "type": "new_event",    "payload": { ...EventResponse } }
{ "type": "event_update", "payload": { ...EventResponse } }
{ "type": "ping" }
```

### Push Notifications

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/push/vapid-public-key` | Get VAPID public key |
| `POST` | `/api/push/subscribe` | Register browser subscription |
| `DELETE` | `/api/push/unsubscribe` | Remove subscription |

### Health

```
GET /health  ->  { "status": "ok", "ws_clients": 2, "mock_sdr": true, "llm_provider": "mock" }
```

Interactive docs: **http://localhost:8000/docs**

---

## Event Schema

```json
{
  "id": 42,
  "event_type": "fire",
  "severity": "high",
  "address": "Market St & 5th St",
  "description": "Structure fire with smoke showing from two-story residential.",
  "raw_transcript": "Engine 7, Engine 12... respond to a structure fire at Market St...",
  "latitude": 37.783621,
  "longitude": -122.407834,
  "timestamp": "2026-03-31T14:22:05",
  "source_frequency": "462562500",
  "confidence": 0.95,
  "is_active": true
}
```

---

## Project Structure

```
CityRadar/
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI app + startup pipeline
│   │   ├── config.py          # Pydantic settings from .env
│   │   ├── database.py        # SQLAlchemy + SQLite
│   │   ├── models.py          # ORM models (Event, PushSubscription)
│   │   ├── schemas.py         # Pydantic request/response schemas
│   │   ├── routers/
│   │   │   ├── events.py      # REST CRUD
│   │   │   ├── websocket.py   # WS connection manager
│   │   │   └── push.py        # Push subscription endpoints
│   │   ├── services/
│   │   │   ├── sdr_simulator.py    # Mock SDR broadcast generator
│   │   │   ├── transcription.py    # Whisper wrapper
│   │   │   ├── event_extractor.py  # LLM extraction (OpenAI/Anthropic/mock)
│   │   │   └── push_notification.py # Web Push sender
│   │   └── utils/
│   │       └── geo.py         # Nominatim geocoding helper
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── public/sw.js           # Service Worker for push notifications
│   ├── src/
│   │   ├── main.jsx
│   │   ├── App.jsx            # Root layout, stats bar
│   │   ├── components/
│   │   │   ├── Map.jsx        # MapBox GL JS with severity markers
│   │   │   ├── EventList.jsx  # Sidebar event list
│   │   │   ├── EventCard.jsx  # Single event card + clear button
│   │   │   ├── EventFilter.jsx # Type/severity/active filters
│   │   │   └── NotificationBell.jsx # Push subscribe toggle
│   │   ├── hooks/
│   │   │   ├── useWebSocket.js       # Auto-reconnect WS client
│   │   │   └── usePushNotification.js # VAPID push subscribe/unsub
│   │   ├── store/eventStore.js  # Zustand global state
│   │   ├── services/api.js      # Fetch wrapper for REST API
│   │   └── styles/index.css     # Full dark-theme CSS
│   ├── package.json
│   ├── vite.config.js
│   └── Dockerfile
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## Roadmap (post-MVP)

- [ ] PostgreSQL + PostGIS for spatial queries
- [ ] Multi-city / multi-frequency support
- [ ] Historical playback / time-scrubber
- [ ] Mobile app (React Native)
- [ ] P25 digital decode (op25 / DSDPlus integration)
- [ ] Incident clustering (group related events)
- [ ] Agency-specific unit tracking (unit callsign -> map icon)
- [ ] Telegram / Slack alert forwarding

import { useEffect, useState } from 'react'
import Map from './components/Map'
import EventList from './components/EventList'
import NotificationBell from './components/NotificationBell'
import { useWebSocket } from './hooks/useWebSocket'
import { useEventStore } from './store/eventStore'
import { api } from './services/api'

export default function App() {
  const [selectedEvent, setSelectedEvent] = useState(null)
  const [stats, setStats] = useState({})
  const setEvents = useEventStore((s) => s.setEvents)

  // Start WebSocket listener
  useWebSocket()

  // Initial event fetch
  useEffect(() => {
    api.getEvents({ active_only: true, hours: 24, limit: 200 })
      .then(setEvents)
      .catch(console.error)

    api.getStats()
      .then(setStats)
      .catch(console.error)
  }, [setEvents])

  // Refresh stats whenever events change
  useEffect(() => {
    const id = setInterval(() => {
      api.getStats().then(setStats).catch(() => {})
    }, 30_000)
    return () => clearInterval(id)
  }, [])

  const totalActive = Object.values(stats).reduce(
    (sum, bySev) => sum + Object.values(bySev).reduce((a, b) => a + b, 0), 0
  )

  return (
    <div className="app-layout">
      {/* ── Top bar ─────────────────────────────────────── */}
      <header className="topbar">
        <div className="topbar-brand">
          <span className="brand-icon">📡</span>
          <span className="brand-name">CityRadar</span>
          <span className="brand-sub">Real-Time Safety Map</span>
        </div>

        <div className="topbar-stats">
          {['fire', 'medical', 'police', 'accident'].map((type) => {
            const count = stats[type]
              ? Object.values(stats[type]).reduce((a, b) => a + b, 0)
              : 0
            const icons = { fire: '🔥', medical: '🚑', police: '🚔', accident: '🚗' }
            return (
              <div key={type} className="stat-chip">
                {icons[type]} {count}
              </div>
            )
          })}
          <div className="stat-chip total">Total: {totalActive}</div>
        </div>

        <NotificationBell />
      </header>

      {/* ── Main layout: sidebar + map ──────────────────── */}
      <div className="main-content">
        <EventList
          selectedId={selectedEvent?.id}
          onSelectEvent={setSelectedEvent}
        />
        <div className="map-wrapper">
          <Map onSelectEvent={setSelectedEvent} />

          {/* Selected event detail panel */}
          {selectedEvent && (
            <div className="event-detail-panel">
              <button
                className="detail-close"
                onClick={() => setSelectedEvent(null)}
                aria-label="Close"
              >×</button>
              <div className="detail-type">
                {selectedEvent.event_type.toUpperCase()} — {selectedEvent.severity.toUpperCase()}
              </div>
              <div className="detail-address">{selectedEvent.address || 'Unknown location'}</div>
              <div className="detail-desc">{selectedEvent.description}</div>
              <div className="detail-transcript">
                <strong>Transcript:</strong> {selectedEvent.raw_transcript}
              </div>
              {selectedEvent.latitude && (
                <div className="detail-coords">
                  {selectedEvent.latitude.toFixed(5)}, {selectedEvent.longitude.toFixed(5)}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

import { formatDistanceToNow } from 'date-fns'
import { api } from '../services/api'
import { useEventStore } from '../store/eventStore'

const SEVERITY_CLASS = { low: 'sev-low', medium: 'sev-medium', high: 'sev-high', critical: 'sev-critical' }
const ICONS = { fire: '🔥', medical: '🚑', police: '🚔', accident: '🚗', other: '📻' }

export default function EventCard({ event, selected, onClick }) {
  const updateEvent = useEventStore((s) => s.updateEvent)

  async function handleClear(e) {
    e.stopPropagation()
    try {
      const updated = await api.clearEvent(event.id)
      updateEvent(updated)
    } catch (err) {
      console.error('Clear failed', err)
    }
  }

  const ago = formatDistanceToNow(new Date(event.timestamp), { addSuffix: true })

  return (
    <div
      className={`event-card ${SEVERITY_CLASS[event.severity] || ''} ${selected ? 'selected' : ''} ${!event.is_active ? 'cleared' : ''}`}
      onClick={onClick}
      role="button"
      tabIndex={0}
      onKeyDown={(e) => e.key === 'Enter' && onClick?.()}
    >
      <div className="card-header">
        <span className="event-icon">{ICONS[event.event_type] || '📻'}</span>
        <span className="event-type">{event.event_type.toUpperCase()}</span>
        <span className={`severity-badge ${SEVERITY_CLASS[event.severity]}`}>
          {event.severity}
        </span>
        {event.is_active && (
          <button className="clear-btn" onClick={handleClear} title="Mark as cleared">
            ✓
          </button>
        )}
      </div>

      {event.address && (
        <div className="card-address">📍 {event.address}</div>
      )}

      {event.description && (
        <div className="card-desc">{event.description}</div>
      )}

      <div className="card-meta">
        <span className="card-time">{ago}</span>
        {!event.is_active && <span className="cleared-tag">CLEARED</span>}
      </div>
    </div>
  )
}

import { useEventStore } from '../store/eventStore'

const EVENT_TYPES = ['', 'fire', 'medical', 'police', 'accident', 'other']
const SEVERITIES  = ['', 'low', 'medium', 'high', 'critical']

const LABELS = {
  '': 'All',
  fire: '🔥 Fire', medical: '🚑 Medical', police: '🚔 Police',
  accident: '🚗 Accident', other: '📻 Other',
  low: 'Low', medium: 'Medium', high: 'High', critical: 'Critical',
}

export default function EventFilter() {
  const { filters, setFilter } = useEventStore()

  return (
    <div className="event-filter">
      <div className="filter-group">
        <label>Type</label>
        <div className="filter-chips">
          {EVENT_TYPES.map((t) => (
            <button
              key={t || 'all-type'}
              className={`chip ${filters.eventType === t ? 'active' : ''}`}
              onClick={() => setFilter('eventType', t)}
            >
              {LABELS[t]}
            </button>
          ))}
        </div>
      </div>

      <div className="filter-group">
        <label>Severity</label>
        <div className="filter-chips">
          {SEVERITIES.map((s) => (
            <button
              key={s || 'all-sev'}
              className={`chip severity-${s} ${filters.severity === s ? 'active' : ''}`}
              onClick={() => setFilter('severity', s)}
            >
              {LABELS[s]}
            </button>
          ))}
        </div>
      </div>

      <label className="toggle-label">
        <input
          type="checkbox"
          checked={filters.activeOnly}
          onChange={(e) => setFilter('activeOnly', e.target.checked)}
        />
        Active only
      </label>
    </div>
  )
}

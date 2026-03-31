import { useEventStore } from '../store/eventStore'
import EventCard from './EventCard'
import EventFilter from './EventFilter'

export default function EventList({ selectedId, onSelectEvent }) {
  const sortedEvents = useEventStore((s) => s.sortedFilteredEvents())
  const wsConnected   = useEventStore((s) => s.wsConnected)

  return (
    <aside className="event-list">
      <div className="list-header">
        <h2>Events</h2>
        <div className={`ws-indicator ${wsConnected ? 'connected' : 'disconnected'}`}>
          <span className="ws-dot" />
          {wsConnected ? 'Live' : 'Reconnecting…'}
        </div>
      </div>

      <EventFilter />

      <div className="list-count">{sortedEvents.length} event{sortedEvents.length !== 1 ? 's' : ''}</div>

      <div className="list-scroll">
        {sortedEvents.length === 0 ? (
          <div className="list-empty">No events match the current filters.</div>
        ) : (
          sortedEvents.map((ev) => (
            <EventCard
              key={ev.id}
              event={ev}
              selected={ev.id === selectedId}
              onClick={() => onSelectEvent?.(ev)}
            />
          ))
        )}
      </div>
    </aside>
  )
}

import { create } from 'zustand'

const SEVERITY_ORDER = { low: 0, medium: 1, high: 2, critical: 3 }

export const useEventStore = create((set, get) => ({
  events: [],          // all events from initial fetch + WS
  wsConnected: false,
  filters: {
    eventType: '',     // '' = all
    severity: '',      // '' = all
    activeOnly: true,
  },

  setWsConnected: (v) => set({ wsConnected: v }),

  setFilter: (key, value) =>
    set((s) => ({ filters: { ...s.filters, [key]: value } })),

  setEvents: (events) => set({ events }),

  addEvent: (event) =>
    set((s) => {
      // Deduplicate by id, newest first
      const existing = s.events.find((e) => e.id === event.id)
      if (existing) return s
      return { events: [event, ...s.events] }
    }),

  updateEvent: (updated) =>
    set((s) => ({
      events: s.events.map((e) => (e.id === updated.id ? updated : e)),
    })),

  filteredEvents: () => {
    const { events, filters } = get()
    return events.filter((e) => {
      if (filters.eventType && e.event_type !== filters.eventType) return false
      if (filters.severity && e.severity !== filters.severity) return false
      if (filters.activeOnly && !e.is_active) return false
      return true
    })
  },

  // Sorted by severity desc, then timestamp desc
  sortedFilteredEvents: () => {
    return get()
      .filteredEvents()
      .slice()
      .sort((a, b) => {
        const sd = SEVERITY_ORDER[b.severity] - SEVERITY_ORDER[a.severity]
        if (sd !== 0) return sd
        return new Date(b.timestamp) - new Date(a.timestamp)
      })
  },
}))

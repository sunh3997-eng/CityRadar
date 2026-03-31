import { useEffect, useRef, useState } from 'react'
import mapboxgl from 'mapbox-gl'
import { useEventStore } from '../store/eventStore'

// Injected at build time from VITE_MAPBOX_TOKEN env var
mapboxgl.accessToken = import.meta.env.VITE_MAPBOX_TOKEN || ''

const SEVERITY_COLORS = {
  low:      '#3b82f6',  // blue
  medium:   '#f59e0b',  // amber
  high:     '#ef4444',  // red
  critical: '#7c3aed',  // purple
}

const EVENT_ICONS = {
  fire:     '🔥',
  medical:  '🚑',
  police:   '🚔',
  accident: '🚗',
  other:    '📻',
}

export default function Map({ onSelectEvent }) {
  const mapContainer = useRef(null)
  const mapRef = useRef(null)
  const markersRef = useRef({})   // id → mapboxgl.Marker
  const [mapReady, setMapReady] = useState(false)

  const events = useEventStore((s) => s.filteredEvents())

  // Initialise map once
  useEffect(() => {
    if (mapRef.current) return

    const map = new mapboxgl.Map({
      container: mapContainer.current,
      style: 'mapbox://styles/mapbox/dark-v11',
      center: [-122.4194, 37.7749],  // San Francisco
      zoom: 12,
    })

    map.addControl(new mapboxgl.NavigationControl(), 'top-right')
    map.addControl(new mapboxgl.GeolocateControl({ trackUserLocation: true }), 'top-right')

    map.on('load', () => {
      setMapReady(true)
    })

    mapRef.current = map
    return () => {
      map.remove()
      mapRef.current = null
    }
  }, [])

  // Sync markers with filtered events
  useEffect(() => {
    if (!mapReady) return
    const map = mapRef.current
    const currentIds = new Set(events.map((e) => e.id))

    // Remove stale markers
    Object.keys(markersRef.current).forEach((id) => {
      if (!currentIds.has(Number(id))) {
        markersRef.current[id].remove()
        delete markersRef.current[id]
      }
    })

    // Add / update markers
    events.forEach((event) => {
      if (!event.latitude || !event.longitude) return
      if (markersRef.current[event.id]) return  // already on map

      const el = document.createElement('div')
      el.className = 'map-marker'
      el.style.cssText = `
        width: 36px; height: 36px;
        border-radius: 50%;
        background: ${SEVERITY_COLORS[event.severity] || '#6b7280'};
        border: 3px solid white;
        display: flex; align-items: center; justify-content: center;
        font-size: 16px; cursor: pointer;
        box-shadow: 0 2px 8px rgba(0,0,0,0.5);
        transition: transform 0.15s;
      `
      el.textContent = EVENT_ICONS[event.event_type] || '📻'
      el.title = `${event.event_type} — ${event.severity}`

      el.addEventListener('mouseenter', () => { el.style.transform = 'scale(1.25)' })
      el.addEventListener('mouseleave', () => { el.style.transform = 'scale(1)' })
      el.addEventListener('click', () => onSelectEvent?.(event))

      const popup = new mapboxgl.Popup({ offset: 25, closeButton: false })
        .setHTML(`
          <div style="font-family: sans-serif; min-width: 180px;">
            <div style="font-weight: 700; margin-bottom: 4px;">
              ${EVENT_ICONS[event.event_type]} ${event.event_type.toUpperCase()}
              <span style="background:${SEVERITY_COLORS[event.severity]};color:white;
                border-radius:4px;padding:1px 6px;font-size:11px;margin-left:6px;">
                ${event.severity}
              </span>
            </div>
            <div style="font-size:12px;color:#374151;">${event.address || 'Unknown location'}</div>
            ${event.description ? `<div style="font-size:12px;margin-top:6px;">${event.description}</div>` : ''}
          </div>
        `)

      const marker = new mapboxgl.Marker(el)
        .setLngLat([event.longitude, event.latitude])
        .setPopup(popup)
        .addTo(map)

      markersRef.current[event.id] = marker
    })
  }, [events, mapReady, onSelectEvent])

  return (
    <div
      ref={mapContainer}
      style={{ width: '100%', height: '100%' }}
      aria-label="City safety event map"
    />
  )
}

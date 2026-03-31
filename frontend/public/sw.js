/**
 * Service Worker for CityRadar Web Push Notifications.
 * Registered by usePushNotification.js hook.
 */

self.addEventListener('push', (event) => {
  let data = { title: 'CityRadar Alert', body: 'New public safety event.', event_id: null }
  try {
    data = event.data.json()
  } catch (_) {}

  const options = {
    body: data.body,
    icon: '/radar.svg',
    badge: '/radar.svg',
    tag: `cityradar-event-${data.event_id || Date.now()}`,
    renotify: true,
    data: { event_id: data.event_id, lat: data.lat, lon: data.lon },
  }

  event.waitUntil(self.registration.showNotification(data.title, options))
})

self.addEventListener('notificationclick', (event) => {
  event.notification.close()
  const { event_id } = event.notification.data || {}
  const url = event_id ? `/?event=${event_id}` : '/'
  event.waitUntil(clients.openWindow(url))
})

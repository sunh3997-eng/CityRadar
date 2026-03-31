const BASE = '/api'

async function request(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options,
  })
  if (!res.ok) {
    const detail = await res.text()
    throw new Error(`${res.status} ${detail}`)
  }
  if (res.status === 204) return null
  return res.json()
}

export const api = {
  getEvents: (params = {}) => {
    const q = new URLSearchParams(params).toString()
    return request(`/events/?${q}`)
  },
  getEvent: (id) => request(`/events/${id}`),
  clearEvent: (id) => request(`/events/${id}/clear`, { method: 'PATCH' }),
  getStats: () => request('/events/stats'),

  getVapidPublicKey: () => request('/push/vapid-public-key'),
  subscribe: (subscription, filters = {}) =>
    request('/push/subscribe', {
      method: 'POST',
      body: JSON.stringify({
        endpoint: subscription.endpoint,
        keys: {
          p256dh: btoa(
            String.fromCharCode(...new Uint8Array(subscription.getKey('p256dh')))
          ),
          auth: btoa(
            String.fromCharCode(...new Uint8Array(subscription.getKey('auth')))
          ),
        },
        ...filters,
      }),
    }),
  unsubscribe: (endpoint) =>
    request(`/push/unsubscribe?endpoint=${encodeURIComponent(endpoint)}`, {
      method: 'DELETE',
    }),
}

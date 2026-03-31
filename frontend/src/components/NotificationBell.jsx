import { usePushNotification } from '../hooks/usePushNotification'

export default function NotificationBell() {
  const { supported, subscribed, loading, error, subscribe, unsubscribe } =
    usePushNotification()

  if (!supported) return null

  return (
    <div className="notif-bell" title={subscribed ? 'Notifications on' : 'Enable push notifications'}>
      <button
        className={`bell-btn ${subscribed ? 'active' : ''}`}
        onClick={subscribed ? unsubscribe : subscribe}
        disabled={loading}
        aria-label={subscribed ? 'Disable notifications' : 'Enable notifications'}
      >
        {loading ? '⏳' : subscribed ? '🔔' : '🔕'}
      </button>
      {error && <span className="bell-error" title={error}>⚠</span>}
    </div>
  )
}

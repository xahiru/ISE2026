import { useCallback, useEffect, useState } from 'react'
import { Bell, Check, Loader2, X } from 'lucide-react'
import { useAuth } from '../context/AuthContext.jsx'
import { useLanguage } from '../context/LanguageContext.jsx'
import { getNotifications, markNotificationRead } from '../services/api.js'

export default function NotificationCenter({ open, onClose }) {
  const { token } = useAuth()
  const { t, language } = useLanguage()
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(false)
  const [workingId, setWorkingId] = useState('')
  const [error, setError] = useState('')

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const result = await getNotifications(token)
      setItems(result.items || [])
    } catch (err) {
      setError(err.message || t('Could not load notifications.'))
    } finally {
      setLoading(false)
    }
  }, [token, t])

  useEffect(() => {
    if (open) load()
  }, [open, load])

  async function markRead(item) {
    if (item.read_at) return
    setWorkingId(item.id)
    setError('')
    try {
      await markNotificationRead(item.id, token)
      setItems((current) => current.map((candidate) =>
        candidate.id === item.id ? { ...candidate, read_at: new Date().toISOString() } : candidate
      ))
    } catch (err) {
      setError(err.message || t('Could not update this notification.'))
    } finally {
      setWorkingId('')
    }
  }

  if (!open) return null
  const dateLabel = (value) => {
    if (!value) return ''
    const date = new Date(value)
    return Number.isNaN(date.getTime()) ? String(value) : date.toLocaleString(language === 'zh' ? 'zh-CN' : 'en')
  }

  return <div className="notification-backdrop" role="presentation" onMouseDown={(event) => {
    if (event.target === event.currentTarget) onClose()
  }}>
    <section className="notification-drawer" role="dialog" aria-modal="true" aria-labelledby="notification-title">
      <header className="notification-drawer-header">
        <div><span className="eyebrow">{t('ACCOUNT UPDATES')}</span><h2 id="notification-title">{t('Notifications')}</h2></div>
        <button type="button" className="notification-close" onClick={onClose} aria-label={t('Close')}><X size={18}/></button>
      </header>
      {error && <p className="contacts-feedback contacts-error" role="alert">{error}</p>}
      {loading ? <div className="contacts-empty-inline"><Loader2 className="spin" size={18}/><span>{t('Loading notifications…')}</span></div>
        : items.length ? <div className="notification-list">{items.map((item) => <article className={`notification-row ${item.read_at ? 'is-read' : 'is-unread'}`} key={item.id}>
          <span className="notification-row-icon"><Bell size={16}/></span>
          <div className="notification-row-copy"><b>{item.title}</b><p>{item.message}</p><small>{dateLabel(item.created_at)}</small></div>
          {!item.read_at && <button type="button" className="notification-mark-read" disabled={workingId === item.id} onClick={() => markRead(item)} aria-label={t('Mark as read')}>
            {workingId === item.id ? <Loader2 className="spin" size={15}/> : <Check size={15}/>}
          </button>}
        </article>)}</div>
        : <div className="contacts-empty-inline"><Bell size={18}/><span>{t('You are all caught up.')}</span></div>}
    </section>
  </div>
}

import { useCallback, useEffect, useState } from 'react'
import { Bell, Check, RefreshCw, Trash2 } from 'lucide-react'
import api, { getErrorMessage } from '../api/client'
import { useAuth } from '../context/AuthContext'
import { useLanguage } from '../context/LanguageContext'
import {
  EmptyState,
  ErrorBanner,
  LoadingState,
  SuccessBanner,
} from '../components/StatusFeedback'

export default function NotificationsPage() {
  const { user, selectedPatientId } = useAuth()
  const { t } = useLanguage()
  const [notifications, setNotifications] = useState([])
  const [reminders, setReminders] = useState([])
  const [loading, setLoading] = useState(true)
  const [evaluating, setEvaluating] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const loadAll = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const [notifRes, evalRes] = await Promise.all([
        api.get('/notifications'),
        api.post(
          '/notifications/evaluate',
          user?.role !== 'patient' && selectedPatientId
            ? { patient_id: selectedPatientId }
            : {}
        ),
      ])
      setNotifications(notifRes.data.notifications || [])
      setReminders(evalRes.data.reminders || [])
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to load notifications'))
    } finally {
      setLoading(false)
    }
  }, [user?.role, selectedPatientId])

  useEffect(() => {
    loadAll()
  }, [loadAll])

  const evaluateNow = async () => {
    setEvaluating(true)
    setError('')
    try {
      const { data } = await api.post(
        '/notifications/evaluate',
        user?.role !== 'patient' && selectedPatientId
          ? { patient_id: selectedPatientId }
          : {}
      )
      setReminders(data.reminders || [])
      setSuccess(`Evaluated ${data.count} live reminder(s).`)
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to evaluate reminders'))
    } finally {
      setEvaluating(false)
    }
  }

  const markRead = async (id) => {
    setError('')
    try {
      await api.put(`/notifications/${id}`, { read: true })
      await loadAll()
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to mark notification read'))
    }
  }

  const dismiss = async (id) => {
    setError('')
    try {
      await api.delete(`/notifications/${id}`)
      await loadAll()
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to dismiss notification'))
    }
  }

  if (loading) return <LoadingState label="Loading notifications and reminders..." />

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">{t('notificationsTitle')}</h1>
          <p className="text-sm text-slate-600">{t('notificationsSub')}</p>
        </div>
        <button
          type="button"
          onClick={evaluateNow}
          disabled={evaluating}
          className="inline-flex items-center gap-2 rounded-xl bg-teal-600 px-4 py-2 text-xs font-semibold text-white hover:bg-teal-700 disabled:opacity-60"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${evaluating ? 'animate-spin' : ''}`} aria-hidden="true" />
          {t('refreshReminderBtn')}
        </button>
      </div>

      <ErrorBanner message={error} onDismiss={() => setError('')} />
      <SuccessBanner message={success} onDismiss={() => setSuccess('')} />

      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
        <h2 className="mb-3 text-sm font-bold text-slate-900">
          {t('liveEvalTitle')} ({reminders.length})
        </h2>
        {reminders.length === 0 ? (
          <p className="text-xs text-slate-500">
            No upcoming, due, or overdue items in the current 24-hour evaluation window.
          </p>
        ) : (
          <ul className="divide-y divide-slate-100">
            {reminders.map((item, idx) => (
              <li key={`${item.related_id}-${idx}`} className="flex items-center justify-between gap-3 py-2.5 text-xs">
                <div>
                  <p className="font-semibold text-slate-900">{item.title}</p>
                  <p className="text-slate-600">{item.message}</p>
                </div>
                <span
                  className={`rounded-full px-2.5 py-0.5 font-semibold uppercase ${
                    item.type === 'overdue'
                      ? 'bg-rose-100 text-rose-700'
                      : item.type === 'due'
                      ? 'bg-amber-100 text-amber-800'
                      : 'bg-sky-100 text-sky-700'
                  }`}
                >
                  {item.type}
                </span>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="space-y-3">
        <h2 className="text-sm font-bold text-slate-900">
          {t('savedNotificationsTitle')} ({notifications.length})
        </h2>
        {notifications.length === 0 ? (
          <EmptyState
            icon={Bell}
            title="Inbox clear"
            description="No saved in-app notifications."
          />
        ) : (
          notifications.map((note) => (
            <div
              key={note.id}
              className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-xs"
            >
              <div>
                <div className="flex items-center gap-2">
                  <h3 className="text-sm font-bold text-slate-900">{note.title}</h3>
                  <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-medium uppercase text-slate-600">
                    {note.status}
                  </span>
                </div>
                <p className="mt-1 text-xs text-slate-600">{note.message}</p>
              </div>
              <div className="flex gap-2">
                {note.status === 'pending' && (
                  <button
                    type="button"
                    onClick={() => markRead(note.id)}
                    className="inline-flex items-center gap-1 rounded-lg border border-teal-200 bg-teal-50 px-3 py-1.5 text-xs font-semibold text-teal-700 hover:bg-teal-100"
                  >
                    <Check className="h-3.5 w-3.5" aria-hidden="true" />
                    {t('markReadBtn')}
                  </button>
                )}
                {note.status !== 'dismissed' && (
                  <button
                    type="button"
                    onClick={() => dismiss(note.id)}
                    className="rounded-lg border border-slate-200 p-1.5 text-slate-500 hover:bg-slate-100"
                    aria-label="Dismiss notification"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                )}
              </div>
            </div>
          ))
        )}
      </section>
    </div>
  )
}


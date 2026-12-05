import { useCallback, useEffect, useState } from 'react'
import { Calendar, Plus, XCircle } from 'lucide-react'
import api, { getErrorMessage } from '../api/client'
import { useAuth } from '../context/AuthContext'
import { useLanguage } from '../context/LanguageContext'
import { AttachmentGallery, PhotoUploadZone } from '../components/PhotoUploadZone'
import {
  EmptyState,
  ErrorBanner,
  LoadingState,
  SuccessBanner,
} from '../components/StatusFeedback'

export default function AppointmentsPage() {
  const { user, selectedPatientId } = useAuth()
  const { t } = useLanguage()
  const targetPatientId = user?.role === 'patient' ? user?.id : selectedPatientId

  const [appointments, setAppointments] = useState([])
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [attachments, setAttachments] = useState([])
  const [form, setForm] = useState({
    title: '',
    scheduled_at: '',
    clinician_name: '',
    location: '',
    duration_minutes: 30,
    timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC',
    notes: '',
  })

  const loadAppointments = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const query = targetPatientId ? `?patient_id=${targetPatientId}` : ''
      const { data } = await api.get(`/appointments${query}`)
      setAppointments(data.appointments || [])
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to load appointments'))
    } finally {
      setLoading(false)
    }
  }, [targetPatientId])

  useEffect(() => {
    loadAppointments()
  }, [loadAppointments])

  const handleCreate = async (e) => {
    e.preventDefault()
    setError('')
    setSuccess('')
    try {
      setSaving(true)
      const isoDate = new Date(form.scheduled_at).toISOString()
      await api.post('/appointments', {
        patient_id: targetPatientId,
        title: form.title.trim(),
        scheduled_at: isoDate,
        timezone: form.timezone.trim() || 'UTC',
        duration_minutes: Number(form.duration_minutes) || 30,
        clinician_name: form.clinician_name.trim() || undefined,
        location: form.location.trim() || undefined,
        notes: form.notes.trim() || undefined,
        attachments,
      })
      setForm((prev) => ({
        ...prev,
        title: '',
        scheduled_at: '',
        clinician_name: '',
        location: '',
        notes: '',
      }))
      setAttachments([])
      setSuccess('Appointment scheduled.')
      await loadAppointments()
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to schedule appointment'))
    } finally {
      setSaving(false)
    }
  }

  const handleCancel = async (id) => {
    setError('')
    setSuccess('')
    try {
      await api.delete(`/appointments/${id}`)
      setSuccess('Appointment cancelled.')
      await loadAppointments()
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to cancel appointment'))
    }
  }

  const handleComplete = async (id) => {
    setError('')
    setSuccess('')
    try {
      await api.put(`/appointments/${id}`, { status: 'completed' })
      setSuccess('Appointment marked completed.')
      await loadAppointments()
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to update appointment'))
    }
  }

  if (loading) return <LoadingState label="Loading hospital appointments..." />

  if (!targetPatientId && appointments.length === 0) {
    return (
      <EmptyState
        icon={Calendar}
        title="No patient selected"
        description="Select an authorized patient chart to view or schedule appointments."
      />
    )
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">{t('apptsTitle')}</h1>
        <p className="text-sm text-slate-600">{t('apptsSub')}</p>
      </div>

      <ErrorBanner message={error} onDismiss={() => setError('')} />
      <SuccessBanner message={success} onDismiss={() => setSuccess('')} />

      <form
        onSubmit={handleCreate}
        className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-2xs"
      >
        <h2 className="flex items-center gap-2 text-sm font-bold text-slate-900">
          <Plus className="h-4 w-4 text-teal-600" aria-hidden="true" />
          {t('scheduleApptHeading')}
        </h2>
        <div className="grid gap-3 sm:grid-cols-3">
          <div>
            <label htmlFor="appt-title" className="mb-1 block text-xs font-semibold text-slate-700">
              {t('apptTitleLabel')} *
            </label>
            <input
              id="appt-title"
              type="text"
              required
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
              placeholder="Cardiology Checkup"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-500 focus:outline-none"
            />
          </div>
          <div>
            <label htmlFor="appt-when" className="mb-1 block text-xs font-semibold text-slate-700">
              {t('dateTimeLabel')} *
            </label>
            <input
              id="appt-when"
              type="datetime-local"
              required
              value={form.scheduled_at}
              onChange={(e) => setForm({ ...form, scheduled_at: e.target.value })}
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-500 focus:outline-none"
            />
          </div>
          <div>
            <label htmlFor="appt-duration" className="mb-1 block text-xs font-semibold text-slate-700">
              {t('durationLabel')}
            </label>
            <input
              id="appt-duration"
              type="number"
              min={1}
              max={1440}
              value={form.duration_minutes}
              onChange={(e) => setForm({ ...form, duration_minutes: e.target.value })}
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-500 focus:outline-none"
            />
          </div>
          <div>
            <label htmlFor="appt-clinician" className="mb-1 block text-xs font-semibold text-slate-700">
              {t('clinicianLabel')}
            </label>
            <input
              id="appt-clinician"
              type="text"
              value={form.clinician_name}
              onChange={(e) => setForm({ ...form, clinician_name: e.target.value })}
              placeholder="Dr. Synthetic"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-500 focus:outline-none"
            />
          </div>
          <div>
            <label htmlFor="appt-loc" className="mb-1 block text-xs font-semibold text-slate-700">
              {t('locationLabel')}
            </label>
            <input
              id="appt-loc"
              type="text"
              value={form.location}
              onChange={(e) => setForm({ ...form, location: e.target.value })}
              placeholder="Outpatient Wing B"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-500 focus:outline-none"
            />
          </div>
          <div>
            <label htmlFor="appt-notes" className="mb-1 block text-xs font-semibold text-slate-700">
              {t('notesLabel')}
            </label>
            <input
              id="appt-notes"
              type="text"
              value={form.notes}
              onChange={(e) => setForm({ ...form, notes: e.target.value })}
              placeholder="Bring latest lab sheet"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-500 focus:outline-none"
            />
          </div>
        </div>

        <PhotoUploadZone
          patientId={targetPatientId}
          category="appointment"
          attachments={attachments}
          onChange={setAttachments}
          label="Upload Referral Slip or Appointment Card Photo"
        />

        <div className="flex justify-end">
          <button
            type="submit"
            disabled={saving}
            className="rounded-xl bg-gradient-to-r from-teal-600 to-sky-600 px-5 py-2.5 text-xs font-semibold text-white shadow-xs hover:opacity-95 disabled:opacity-60"
          >
            {saving ? t('saving') : t('createApptBtn')}
          </button>
        </div>
      </form>

      {appointments.length === 0 ? (
        <EmptyState
          icon={Calendar}
          title="No appointments found"
          description="Schedule an appointment above."
        />
      ) : (
        <div className="space-y-3">
          {appointments.map((appt) => (
            <div
              key={appt.id}
              className="rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs"
            >
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2">
                    <h3 className="text-sm font-bold text-slate-900">{appt.title}</h3>
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold uppercase ${
                        appt.status === 'scheduled'
                          ? 'bg-sky-50 text-sky-700'
                          : appt.status === 'completed'
                          ? 'bg-emerald-50 text-emerald-700'
                          : 'bg-rose-50 text-rose-700'
                      }`}
                    >
                      {appt.status}
                    </span>
                  </div>
                  <p className="mt-1 text-xs text-slate-600">
                    {new Date(appt.scheduled_at).toLocaleString()} ({appt.timezone})
                    {appt.duration_minutes ? ` • ${appt.duration_minutes} mins` : ''}
                  </p>
                  {(appt.clinician_name || appt.location) && (
                    <p className="text-xs text-slate-500">
                      {[appt.clinician_name, appt.location].filter(Boolean).join(' • ')}
                    </p>
                  )}
                </div>
                {appt.status === 'scheduled' && (
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => handleComplete(appt.id)}
                      className="rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-1.5 text-xs font-semibold text-emerald-700 hover:bg-emerald-100"
                    >
                      {t('complete')}
                    </button>
                    <button
                      type="button"
                      onClick={() => handleCancel(appt.id)}
                      className="inline-flex items-center gap-1 rounded-lg border border-rose-200 bg-rose-50 px-3 py-1.5 text-xs font-semibold text-rose-700 hover:bg-rose-100"
                    >
                      <XCircle className="h-3.5 w-3.5" aria-hidden="true" />
                      {t('cancel')}
                    </button>
                  </div>
                )}
              </div>

              {appt.attachments && appt.attachments.length > 0 && (
                <div className="mt-3 border-t border-slate-100 pt-3">
                  <AttachmentGallery attachments={appt.attachments} />
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

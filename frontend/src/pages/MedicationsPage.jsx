import { useCallback, useEffect, useState } from 'react'
import { Pill, Plus, Trash2, Volume2 } from 'lucide-react'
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

export default function MedicationsPage() {
  const { user, selectedPatientId } = useAuth()
  const { speak, t } = useLanguage()
  const targetPatientId = user?.role === 'patient' ? user?.id : selectedPatientId

  const [medications, setMedications] = useState([])
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [attachments, setAttachments] = useState([])
  const [form, setForm] = useState({
    name: '',
    dosage_text: '',
    frequency_text: '',
    schedule_times: '08:00, 20:00',
    start_date: new Date().toISOString().slice(0, 10),
    timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC',
    instructions: '',
  })

  const loadMedications = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const query = targetPatientId ? `?patient_id=${targetPatientId}` : ''
      const { data } = await api.get(`/medications${query}`)
      setMedications(data.medications || [])
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to load medications'))
    } finally {
      setLoading(false)
    }
  }, [targetPatientId])

  useEffect(() => {
    loadMedications()
  }, [loadMedications])

  const handleCreate = async (e) => {
    e.preventDefault()
    setError('')
    setSuccess('')
    const times = form.schedule_times
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean)
    try {
      setSaving(true)
      await api.post('/medications', {
        patient_id: targetPatientId,
        name: form.name.trim(),
        dosage_text: form.dosage_text.trim(),
        frequency_text: form.frequency_text.trim() || undefined,
        schedule_times: times,
        start_date: form.start_date,
        timezone: form.timezone.trim() || 'UTC',
        instructions: form.instructions.trim() || undefined,
        attachments,
      })
      setForm((prev) => ({
        ...prev,
        name: '',
        dosage_text: '',
        frequency_text: '',
        instructions: '',
      }))
      setAttachments([])
      setSuccess('Medication schedule and photos added.')
      await loadMedications()
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to add medication'))
    } finally {
      setSaving(false)
    }
  }

  const toggleStatus = async (med) => {
    setError('')
    setSuccess('')
    const nextStatus = med.status === 'active' ? 'stopped' : 'active'
    try {
      await api.put(`/medications/${med.id}`, { status: nextStatus })
      setSuccess(`Medication marked as ${nextStatus}.`)
      await loadMedications()
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to update medication'))
    }
  }

  const handleDelete = async (id) => {
    setError('')
    setSuccess('')
    try {
      await api.delete(`/medications/${id}`)
      setSuccess('Medication removed.')
      await loadMedications()
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to delete medication'))
    }
  }

  if (loading) return <LoadingState label="Loading medication schedules..." />

  if (!targetPatientId && medications.length === 0) {
    return (
      <EmptyState
        icon={Pill}
        title="No patient selected"
        description="Select an authorized patient chart to view or manage medication schedules."
      />
    )
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">{t('medsTitle')}</h1>
        <p className="text-sm text-slate-600">{t('medsSub')}</p>
      </div>

      <ErrorBanner message={error} onDismiss={() => setError('')} />
      <SuccessBanner message={success} onDismiss={() => setSuccess('')} />

      <form
        onSubmit={handleCreate}
        className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-2xs"
      >
        <h2 className="flex items-center gap-2 text-sm font-bold text-slate-900">
          <Plus className="h-4 w-4 text-teal-600" aria-hidden="true" />
          {t('addMedHeading')}
        </h2>
        <div className="grid gap-3 sm:grid-cols-3">
          <div>
            <label htmlFor="med-name" className="mb-1 block text-xs font-semibold text-slate-700">
              {t('medNameLabel')} *
            </label>
            <input
              id="med-name"
              type="text"
              required
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              placeholder="e.g. Metformin"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-500 focus:outline-none"
            />
          </div>
          <div>
            <label htmlFor="med-dosage" className="mb-1 block text-xs font-semibold text-slate-700">
              {t('dosageLabel')} *
            </label>
            <input
              id="med-dosage"
              type="text"
              required
              value={form.dosage_text}
              onChange={(e) => setForm({ ...form, dosage_text: e.target.value })}
              placeholder="e.g. 500mg"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-500 focus:outline-none"
            />
          </div>
          <div>
            <label htmlFor="med-times" className="mb-1 block text-xs font-semibold text-slate-700">
              {t('scheduleTimesLabel')} *
            </label>
            <input
              id="med-times"
              type="text"
              required
              value={form.schedule_times}
              onChange={(e) => setForm({ ...form, schedule_times: e.target.value })}
              placeholder="08:00, 20:00"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-500 focus:outline-none"
            />
          </div>
          <div>
            <label htmlFor="med-start" className="mb-1 block text-xs font-semibold text-slate-700">
              {t('startDateLabel')} *
            </label>
            <input
              id="med-start"
              type="date"
              required
              value={form.start_date}
              onChange={(e) => setForm({ ...form, start_date: e.target.value })}
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-500 focus:outline-none"
            />
          </div>
          <div>
            <label htmlFor="med-tz" className="mb-1 block text-xs font-semibold text-slate-700">
              {t('timezoneLabel')} *
            </label>
            <input
              id="med-tz"
              type="text"
              required
              value={form.timezone}
              onChange={(e) => setForm({ ...form, timezone: e.target.value })}
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-500 focus:outline-none"
            />
          </div>
          <div>
            <label htmlFor="med-inst" className="mb-1 block text-xs font-semibold text-slate-700">
              {t('instructionsLabel')}
            </label>
            <input
              id="med-inst"
              type="text"
              value={form.instructions}
              onChange={(e) => setForm({ ...form, instructions: e.target.value })}
              placeholder="Take after breakfast"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-500 focus:outline-none"
            />
          </div>
        </div>

        <PhotoUploadZone
          patientId={targetPatientId}
          category="medication"
          attachments={attachments}
          onChange={setAttachments}
          label="Upload Photos of Medicine Bottle, Strip, or Prescription"
        />

        <div className="flex justify-end">
          <button
            type="submit"
            disabled={saving}
            className="rounded-xl bg-gradient-to-r from-teal-600 to-sky-600 px-5 py-2.5 text-xs font-semibold text-white shadow-xs hover:opacity-95 disabled:opacity-60"
          >
            {saving ? t('saving') : t('saveMedBtn')}
          </button>
        </div>
      </form>

      {medications.length === 0 ? (
        <EmptyState
          icon={Pill}
          title="No medications scheduled"
          description="Add a medication schedule and optional bottle photo above."
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {medications.map((med) => (
            <div
              key={med.id}
              className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs"
            >
              <div>
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <h3 className="text-base font-bold text-slate-900">{med.name}</h3>
                    <p className="text-xs font-semibold text-teal-700">{med.dosage_text}</p>
                  </div>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold uppercase ${
                      med.status === 'active'
                        ? 'bg-emerald-50 text-emerald-700'
                        : 'bg-slate-100 text-slate-600'
                    }`}
                  >
                    {med.status}
                  </span>
                </div>
                <p className="mt-2 text-xs text-slate-600">
                  Times: {(med.schedule_times || []).join(', ')} ({med.timezone})
                </p>
                <p className="text-xs text-slate-500">Starts {med.start_date}</p>
                {med.instructions && (
                  <p className="mt-1.5 text-xs text-slate-700">{med.instructions}</p>
                )}

                {med.attachments && med.attachments.length > 0 && (
                  <div className="mt-3 border-t border-slate-100 pt-3">
                    <p className="mb-1.5 text-[11px] font-bold uppercase tracking-wide text-slate-500">
                      Medication Photos
                    </p>
                    <AttachmentGallery attachments={med.attachments} />
                  </div>
                )}
              </div>
              <div className="mt-4 flex items-center justify-between gap-2 border-t border-slate-100 pt-3">
                <button
                  type="button"
                  onClick={() =>
                    speak(
                      `Medication ${med.name}, ${med.dosage_text}, scheduled at ${(med.schedule_times || []).join(' and ')}. ${med.instructions || ''}`
                    )
                  }
                  className="inline-flex items-center gap-1 rounded-lg border border-sky-200 bg-sky-50 px-2.5 py-1 text-xs font-semibold text-sky-800 hover:bg-sky-100"
                >
                  <Volume2 className="h-3.5 w-3.5" aria-hidden="true" />
                  {t('listen')}
                </button>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => toggleStatus(med)}
                    className="rounded-lg border border-slate-200 px-3 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100"
                  >
                    {med.status === 'active' ? t('markStopped') : t('reactivate')}
                  </button>
                  <button
                    type="button"
                    onClick={() => handleDelete(med.id)}
                    className="rounded-lg border border-rose-200 p-1.5 text-rose-600 hover:bg-rose-50"
                    aria-label={`Delete ${med.name}`}
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

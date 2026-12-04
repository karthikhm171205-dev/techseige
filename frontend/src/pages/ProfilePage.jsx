import { useEffect, useState } from 'react'
import { Plus, Trash2, UserCircle } from 'lucide-react'
import api, { getErrorMessage } from '../api/client'
import { useAuth } from '../context/AuthContext'
import { PhotoUploadZone } from '../components/PhotoUploadZone'
import {
  EmptyState,
  ErrorBanner,
  LoadingState,
  SuccessBanner,
} from '../components/StatusFeedback'

const EMPTY_FORM = {
  full_name: '',
  date_of_birth: '',
  gender: 'prefer_not_to_say',
  blood_group: 'unknown',
  phone: '',
  allergies_text: '',
  medical_history: [],
  attachments: [],
}

export default function ProfilePage() {
  const { user, selectedPatientId } = useAuth()
  const targetId = user?.role === 'patient' ? user?.id : selectedPatientId

  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [exists, setExists] = useState(false)
  const [form, setForm] = useState(EMPTY_FORM)
  const [newCondition, setNewCondition] = useState({ condition: '', diagnosed_on: '', notes: '' })
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  useEffect(() => {
    let active = true
    async function load() {
      if (!targetId) {
        setLoading(false)
        return
      }
      setLoading(true)
      setError('')
      try {
        const { data } = await api.get(`/patients/${targetId}`)
        if (!active) return
        const p = data.patient
        setExists(true)
        setForm({
          full_name: p.full_name || '',
          date_of_birth: p.date_of_birth || '',
          gender: p.gender || 'prefer_not_to_say',
          blood_group: p.blood_group || 'unknown',
          phone: p.phone || '',
          allergies_text: (p.allergies || []).join(', '),
          medical_history: p.medical_history || [],
          attachments: p.attachments || [],
        })
      } catch (err) {
        if (!active) return
        if (err?.response?.status === 404) {
          setExists(false)
          setForm({
            ...EMPTY_FORM,
            full_name: user?.role === 'patient' ? user?.full_name || '' : '',
          })
        } else {
          setError(getErrorMessage(err, 'Unable to load patient chart'))
        }
      } finally {
        if (active) setLoading(false)
      }
    }
    load()
    return () => {
      active = false
    }
  }, [targetId, user])

  const addHistoryItem = () => {
    if (!newCondition.condition.trim()) return
    const item = { condition: newCondition.condition.trim() }
    if (newCondition.diagnosed_on) item.diagnosed_on = newCondition.diagnosed_on
    if (newCondition.notes.trim()) item.notes = newCondition.notes.trim()
    setForm((prev) => ({
      ...prev,
      medical_history: [...prev.medical_history, item],
    }))
    setNewCondition({ condition: '', diagnosed_on: '', notes: '' })
  }

  const removeHistoryItem = (index) => {
    setForm((prev) => ({
      ...prev,
      medical_history: prev.medical_history.filter((_, idx) => idx !== index),
    }))
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setSuccess('')
    const payload = {
      full_name: form.full_name.trim(),
      date_of_birth: form.date_of_birth,
      gender: form.gender,
      blood_group: form.blood_group,
      phone: form.phone.trim(),
      allergies: form.allergies_text
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean),
      medical_history: form.medical_history,
      attachments: form.attachments,
    }
    try {
      setSaving(true)
      if (exists) {
        await api.put(`/patients/${targetId}`, payload)
        setSuccess('Patient chart and document photos updated.')
      } else {
        await api.post('/patients', payload)
        setExists(true)
        setSuccess('Patient chart created successfully.')
      }
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to save patient chart'))
    } finally {
      setSaving(false)
    }
  }

  if (loading) return <LoadingState label="Loading patient chart..." />

  if (!targetId) {
    return (
      <EmptyState
        icon={UserCircle}
        title="No patient selected"
        description="Select an accessible patient chart from the top bar."
      />
    )
  }

  if (!exists && user?.role !== 'patient') {
    return (
      <EmptyState
        icon={UserCircle}
        title="Patient chart not yet created"
        description="This patient has registered an account but has not filled out their chart yet. You can still inspect or upload medical reports on the Reports page."
      />
    )
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">
          Patient Chart &amp; Medical History
        </h1>
        <p className="text-sm text-slate-600">
          Maintain demographic details, allergies, medical history, and patient ID/insurance photos.
        </p>
      </div>

      <ErrorBanner message={error} onDismiss={() => setError('')} />
      <SuccessBanner message={success} onDismiss={() => setSuccess('')} />

      <form
        onSubmit={handleSubmit}
        className="space-y-5 rounded-2xl border border-slate-200 bg-white p-6 shadow-2xs"
      >
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label htmlFor="prof-name" className="mb-1 block text-xs font-semibold text-slate-700">
              Full name *
            </label>
            <input
              id="prof-name"
              type="text"
              required
              value={form.full_name}
              onChange={(e) => setForm({ ...form, full_name: e.target.value })}
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-500 focus:outline-none"
            />
          </div>

          <div>
            <label htmlFor="prof-dob" className="mb-1 block text-xs font-semibold text-slate-700">
              Date of birth (YYYY-MM-DD) *
            </label>
            <input
              id="prof-dob"
              type="date"
              required
              value={form.date_of_birth}
              onChange={(e) => setForm({ ...form, date_of_birth: e.target.value })}
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-500 focus:outline-none"
            />
          </div>

          <div>
            <label htmlFor="prof-gender" className="mb-1 block text-xs font-semibold text-slate-700">
              Gender
            </label>
            <select
              id="prof-gender"
              value={form.gender}
              onChange={(e) => setForm({ ...form, gender: e.target.value })}
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-500 focus:outline-none"
            >
              <option value="female">Female</option>
              <option value="male">Male</option>
              <option value="other">Other</option>
              <option value="prefer_not_to_say">Prefer not to say</option>
            </select>
          </div>

          <div>
            <label htmlFor="prof-blood" className="mb-1 block text-xs font-semibold text-slate-700">
              Blood group
            </label>
            <select
              id="prof-blood"
              value={form.blood_group}
              onChange={(e) => setForm({ ...form, blood_group: e.target.value })}
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-500 focus:outline-none"
            >
              {['unknown', 'A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-'].map((bg) => (
                <option key={bg} value={bg}>
                  {bg}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="prof-phone" className="mb-1 block text-xs font-semibold text-slate-700">
              Phone
            </label>
            <input
              id="prof-phone"
              type="tel"
              value={form.phone}
              onChange={(e) => setForm({ ...form, phone: e.target.value })}
              placeholder="555-0199"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-500 focus:outline-none"
            />
          </div>

          <div>
            <label htmlFor="prof-allergies" className="mb-1 block text-xs font-semibold text-slate-700">
              Allergies (comma separated)
            </label>
            <input
              id="prof-allergies"
              type="text"
              value={form.allergies_text}
              onChange={(e) => setForm({ ...form, allergies_text: e.target.value })}
              placeholder="penicillin, peanuts"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-500 focus:outline-none"
            />
          </div>
        </div>

        <div className="border-t border-slate-200 pt-4">
          <h2 className="mb-3 text-sm font-bold text-slate-900">Medical History</h2>
          {form.medical_history.length > 0 && (
            <ul className="mb-4 space-y-2">
              {form.medical_history.map((item, idx) => (
                <li
                  key={`${item.condition}-${idx}`}
                  className="flex items-start justify-between gap-3 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5 text-xs"
                >
                  <div>
                    <p className="font-semibold text-slate-900">{item.condition}</p>
                    {item.diagnosed_on && (
                      <p className="text-slate-500">Recorded on {item.diagnosed_on}</p>
                    )}
                    {item.notes && <p className="mt-0.5 text-slate-600">{item.notes}</p>}
                  </div>
                  <button
                    type="button"
                    onClick={() => removeHistoryItem(idx)}
                    className="rounded-lg p-1 text-rose-600 hover:bg-rose-50"
                    aria-label={`Remove ${item.condition}`}
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </li>
              ))}
            </ul>
          )}

          <div className="grid gap-2 sm:grid-cols-4">
            <input
              type="text"
              placeholder="Condition name"
              value={newCondition.condition}
              onChange={(e) => setNewCondition({ ...newCondition, condition: e.target.value })}
              aria-label="New medical condition"
              className="rounded-xl border border-slate-300 px-3 py-2 text-xs focus:border-teal-500 focus:outline-none"
            />
            <input
              type="date"
              value={newCondition.diagnosed_on}
              onChange={(e) => setNewCondition({ ...newCondition, diagnosed_on: e.target.value })}
              aria-label="Diagnosed date"
              className="rounded-xl border border-slate-300 px-3 py-2 text-xs focus:border-teal-500 focus:outline-none"
            />
            <input
              type="text"
              placeholder="Clinical notes"
              value={newCondition.notes}
              onChange={(e) => setNewCondition({ ...newCondition, notes: e.target.value })}
              aria-label="Medical history notes"
              className="rounded-xl border border-slate-300 px-3 py-2 text-xs focus:border-teal-500 focus:outline-none"
            />
            <button
              type="button"
              onClick={addHistoryItem}
              className="inline-flex items-center justify-center gap-1.5 rounded-xl border border-teal-600 px-3 py-2 text-xs font-semibold text-teal-700 hover:bg-teal-50"
            >
              <Plus className="h-3.5 w-3.5" aria-hidden="true" />
              Add condition
            </button>
          </div>
        </div>

        <div className="border-t border-slate-200 pt-4">
          <h2 className="mb-2 text-sm font-bold text-slate-900">
            Hospital ID, Insurance Card &amp; Chart Photos
          </h2>
          <PhotoUploadZone
            patientId={targetId}
            category="profile"
            attachments={form.attachments}
            onChange={(next) => setForm((prev) => ({ ...prev, attachments: next }))}
            label="Upload Photos of Hospital Card, Insurance, or ID Documents"
          />
        </div>

        <div className="flex justify-end">
          <button
            type="submit"
            disabled={saving}
            className="rounded-xl bg-gradient-to-r from-teal-600 to-sky-600 px-5 py-2.5 text-sm font-semibold text-white shadow-xs hover:opacity-95 disabled:opacity-60"
          >
            {saving ? 'Saving...' : exists ? 'Save Chart Changes' : 'Create Patient Chart'}
          </button>
        </div>
      </form>
    </div>
  )
}

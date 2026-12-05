import { useEffect, useState } from 'react'
import { Building2, CreditCard, Plus, Printer, Trash2, UserCircle } from 'lucide-react'
import api, { getErrorMessage } from '../api/client'
import { useAuth } from '../context/AuthContext'
import { useLanguage } from '../context/LanguageContext'
import { PhotoUploadZone } from '../components/PhotoUploadZone'
import {
  EmptyState,
  ErrorBanner,
  LoadingState,
  SuccessBanner,
} from '../components/StatusFeedback'

const EMPTY_FORM = {
  health_card_id: '',
  full_name: '',
  date_of_birth: '',
  gender: 'prefer_not_to_say',
  blood_group: 'unknown',
  phone: '',
  village_town: '',
  district: '',
  phc_name: '',
  preferred_language: 'en',
  allergies_text: '',
  medical_history: [],
  attachments: [],
}

export default function ProfilePage() {
  const { user, selectedPatientId } = useAuth()
  const { t, setLang, languages } = useLanguage()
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
          health_card_id: p.health_card_id || '',
          full_name: p.full_name || '',
          date_of_birth: p.date_of_birth || '',
          gender: p.gender || 'prefer_not_to_say',
          blood_group: p.blood_group || 'unknown',
          phone: p.phone || '',
          village_town: p.village_town || '',
          district: p.district || '',
          phc_name: p.phc_name || '',
          preferred_language: p.preferred_language || 'en',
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
      village_town: form.village_town.trim(),
      district: form.district.trim(),
      phc_name: form.phc_name.trim(),
      preferred_language: form.preferred_language,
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
        setLang(form.preferred_language)
        setSuccess('Patient chart, Rural Health Card, and document photos updated.')
      } else {
        await api.post('/patients', payload)
        const { data } = await api.get(`/patients/${targetId}`)
        setForm((prev) => ({ ...prev, health_card_id: data.patient?.health_card_id || '' }))
        setLang(form.preferred_language)
        setExists(true)
        setSuccess('Patient chart and Rural Health Card created successfully.')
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
      <div className="flex flex-wrap items-center justify-between gap-3 print:hidden">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            {t('profileTitle')}
          </h1>
          <p className="text-sm text-slate-600">{t('profileSub')}</p>
        </div>
        {exists && (
          <button
            type="button"
            onClick={() => window.print()}
            className="inline-flex items-center gap-2 rounded-xl border border-teal-600 bg-white px-4 py-2 text-xs font-bold text-teal-700 hover:bg-teal-50"
          >
            <Printer className="h-4 w-4" aria-hidden="true" />
            {t('printCard')}
          </button>
        )}
      </div>

      {exists && (
        <div className="rounded-2xl border-2 border-teal-600 bg-gradient-to-r from-teal-700 to-sky-700 p-5 text-white shadow-sm">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-teal-100">
                <CreditCard className="h-4 w-4" aria-hidden="true" />
                <span>{t('ruralCardTitle')}</span>
              </div>
              <h2 className="mt-1 text-xl font-extrabold">{form.full_name}</h2>
              <p className="mt-1 text-xs text-teal-50">
                DOB: {form.date_of_birth || '—'} • Blood Group: {form.blood_group || 'unknown'}
              </p>
              <p className="mt-0.5 text-xs text-teal-50">
                Village/Town: {form.village_town || 'Not set'}
                {form.district ? `, ${form.district}` : ''}
                {form.phc_name ? ` • Nearest PHC/Govt Hospital: ${form.phc_name}` : ''}
              </p>
              {form.allergies_text && (
                <p className="mt-2 inline-block rounded-lg bg-amber-400/20 px-2.5 py-1 text-xs font-bold text-amber-100">
                  Allergies: {form.allergies_text}
                </p>
              )}
            </div>
            <div className="rounded-xl bg-white px-4 py-3 text-center text-slate-900 shadow-xs">
              <p className="text-[10px] font-bold uppercase tracking-wider text-slate-500">
                {t('healthCardIdLabel')}
              </p>
              <p className="mt-0.5 font-mono text-lg font-extrabold text-teal-700">
                {form.health_card_id || 'CB-PENDING'}
              </p>
              <p className="text-[10px] text-slate-500">{t('showAtPhc')}</p>
            </div>
          </div>
        </div>
      )}

      <div className="print:hidden space-y-4">
        <ErrorBanner message={error} onDismiss={() => setError('')} />
        <SuccessBanner message={success} onDismiss={() => setSuccess('')} />
      </div>

      <form
        onSubmit={handleSubmit}
        className="space-y-5 rounded-2xl border border-slate-200 bg-white p-6 shadow-2xs print:hidden"
      >
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label htmlFor="prof-name" className="mb-1 block text-xs font-semibold text-slate-700">
              {t('fullNameLabel')} *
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
              {t('dobLabel')} *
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
              {t('genderLabel')}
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
              {t('bloodGroupLabel')}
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
              {t('phoneLabel')}
            </label>
            <input
              id="prof-phone"
              type="tel"
              value={form.phone}
              onChange={(e) => setForm({ ...form, phone: e.target.value })}
              placeholder="9876543210"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-500 focus:outline-none"
            />
          </div>

          <div>
            <label htmlFor="prof-lang" className="mb-1 block text-xs font-semibold text-slate-700">
              {t('preferredLangLabel')}
            </label>
            <select
              id="prof-lang"
              value={form.preferred_language}
              onChange={(e) => setForm({ ...form, preferred_language: e.target.value })}
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-500 focus:outline-none"
            >
              {languages.map((item) => (
                <option key={item.code} value={item.code}>
                  {item.native} ({item.label})
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="rounded-xl border border-sky-100 bg-sky-50/60 p-4">
          <h2 className="mb-3 flex items-center gap-2 text-sm font-bold text-sky-900">
            <Building2 className="h-4 w-4 text-sky-700" aria-hidden="true" />
            {t('ruralSectionTitle')}
          </h2>
          <div className="grid gap-3 sm:grid-cols-3">
            <div>
              <label htmlFor="prof-village" className="mb-1 block text-xs font-semibold text-slate-700">
                {t('villageLabel')}
              </label>
              <input
                id="prof-village"
                type="text"
                value={form.village_town}
                onChange={(e) => setForm({ ...form, village_town: e.target.value })}
                placeholder="e.g. Kanakapura"
                className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm focus:border-teal-500 focus:outline-none"
              />
            </div>
            <div>
              <label htmlFor="prof-district" className="mb-1 block text-xs font-semibold text-slate-700">
                {t('districtLabel')}
              </label>
              <input
                id="prof-district"
                type="text"
                value={form.district}
                onChange={(e) => setForm({ ...form, district: e.target.value })}
                placeholder="e.g. Ramanagara"
                className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm focus:border-teal-500 focus:outline-none"
              />
            </div>
            <div>
              <label htmlFor="prof-phc" className="mb-1 block text-xs font-semibold text-slate-700">
                {t('phcLabel')}
              </label>
              <input
                id="prof-phc"
                type="text"
                value={form.phc_name}
                onChange={(e) => setForm({ ...form, phc_name: e.target.value })}
                placeholder="e.g. Taluk Govt Hospital"
                className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm focus:border-teal-500 focus:outline-none"
              />
            </div>
          </div>
        </div>

        <div>
          <label htmlFor="prof-allergies" className="mb-1 block text-xs font-semibold text-slate-700">
            {t('allergiesLabel')}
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

        <div className="border-t border-slate-200 pt-4">
          <h2 className="mb-3 text-sm font-bold text-slate-900">{t('medicalHistoryTitle')}</h2>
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
              {t('addConditionBtn')}
            </button>
          </div>
        </div>

        <div className="border-t border-slate-200 pt-4">
          <h2 className="mb-2 text-sm font-bold text-slate-900">
            {t('chartDocsTitle')}
          </h2>
          <PhotoUploadZone
            patientId={targetId}
            category="profile"
            attachments={form.attachments}
            onChange={(next) => setForm((prev) => ({ ...prev, attachments: next }))}
            label="Upload Photos of Paper Hospital Card, Govt Scheme Card, or ID"
          />
        </div>

        <div className="flex justify-end">
          <button
            type="submit"
            disabled={saving}
            className="rounded-xl bg-gradient-to-r from-teal-600 to-sky-600 px-5 py-2.5 text-sm font-semibold text-white shadow-xs hover:opacity-95 disabled:opacity-60"
          >
            {saving ? t('saving') : exists ? t('saveChartBtn') : t('createChartBtn')}
          </button>
        </div>
      </form>
    </div>
  )
}

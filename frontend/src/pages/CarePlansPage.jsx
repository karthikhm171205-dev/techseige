import { useCallback, useEffect, useState } from 'react'
import { CheckCircle2, ClipboardList, Plus } from 'lucide-react'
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

export default function CarePlansPage() {
  const { user, selectedPatientId } = useAuth()
  const { t } = useLanguage()
  const targetPatientId = user?.role === 'patient' ? user?.id : selectedPatientId

  const [plans, setPlans] = useState([])
  const [details, setDetails] = useState({})
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [attachments, setAttachments] = useState([])
  const [form, setForm] = useState({
    title: '',
    description: '',
    taskTitle: '',
    taskDue: '',
  })

  const loadPlans = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const query = targetPatientId ? `?patient_id=${targetPatientId}` : ''
      const { data } = await api.get(`/care-plans${query}`)
      const list = data.care_plans || []
      setPlans(list)
      const detailEntries = await Promise.all(
        list.map((p) => api.get(`/care-plans/${p.id}`).then((r) => [p.id, r.data.follow_ups || []]))
      )
      setDetails(Object.fromEntries(detailEntries))
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to load care plans'))
    } finally {
      setLoading(false)
    }
  }, [targetPatientId])

  useEffect(() => {
    loadPlans()
  }, [loadPlans])

  const handleCreate = async (e) => {
    e.preventDefault()
    setError('')
    setSuccess('')
    const followUpTasks = []
    if (form.taskTitle.trim() && form.taskDue) {
      followUpTasks.push({
        title: form.taskTitle.trim(),
        due_at: new Date(form.taskDue).toISOString(),
        timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC',
      })
    }
    try {
      setSaving(true)
      await api.post('/care-plans', {
        patient_id: targetPatientId,
        title: form.title.trim(),
        description: form.description.trim() || undefined,
        follow_up_tasks: followUpTasks,
        attachments,
      })
      setForm({ title: '', description: '', taskTitle: '', taskDue: '' })
      setAttachments([])
      setSuccess('Care plan created.')
      await loadPlans()
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to create care plan'))
    } finally {
      setSaving(false)
    }
  }

  const updateFollowUp = async (planId, taskId, nextStatus) => {
    setError('')
    setSuccess('')
    try {
      await api.put(`/care-plans/${planId}`, {
        follow_up_tasks: [{ id: taskId, status: nextStatus }],
      })
      setSuccess(`Follow-up moved to ${nextStatus}.`)
      await loadPlans()
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to update follow-up status'))
    }
  }

  const updatePlanStatus = async (planId, nextStatus) => {
    setError('')
    setSuccess('')
    try {
      await api.put(`/care-plans/${planId}`, { status: nextStatus })
      setSuccess(`Care plan marked ${nextStatus}.`)
      await loadPlans()
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to update care plan status'))
    }
  }

  if (loading) return <LoadingState label="Loading care plans..." />

  if (!targetPatientId && plans.length === 0) {
    return (
      <EmptyState
        icon={ClipboardList}
        title="No patient selected"
        description="Select an authorized patient chart to view or manage care plans."
      />
    )
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">{t('plansTitle')}</h1>
        <p className="text-sm text-slate-600">{t('plansSub')}</p>
      </div>

      <ErrorBanner message={error} onDismiss={() => setError('')} />
      <SuccessBanner message={success} onDismiss={() => setSuccess('')} />

      <form
        onSubmit={handleCreate}
        className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-2xs"
      >
        <h2 className="flex items-center gap-2 text-sm font-bold text-slate-900">
          <Plus className="h-4 w-4 text-teal-600" aria-hidden="true" />
          {t('createPlanHeading')}
        </h2>
        <div className="grid gap-3 sm:grid-cols-2">
          <div>
            <label htmlFor="cp-title" className="mb-1 block text-xs font-semibold text-slate-700">
              {t('planTitleLabel')} *
            </label>
            <input
              id="cp-title"
              type="text"
              required
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
              placeholder="Post-discharge mobility plan"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-500 focus:outline-none"
            />
          </div>
          <div>
            <label htmlFor="cp-desc" className="mb-1 block text-xs font-semibold text-slate-700">
              {t('planDescLabel')}
            </label>
            <input
              id="cp-desc"
              type="text"
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
              placeholder="Daily physical activity and check-ins"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-500 focus:outline-none"
            />
          </div>
          <div>
            <label htmlFor="cp-task" className="mb-1 block text-xs font-semibold text-slate-700">
              {t('followUpTaskLabel')}
            </label>
            <input
              id="cp-task"
              type="text"
              value={form.taskTitle}
              onChange={(e) => setForm({ ...form, taskTitle: e.target.value })}
              placeholder="Schedule physiotherapy check-in"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-500 focus:outline-none"
            />
          </div>
          <div>
            <label htmlFor="cp-due" className="mb-1 block text-xs font-semibold text-slate-700">
              {t('followUpDueLabel')}
            </label>
            <input
              id="cp-due"
              type="datetime-local"
              value={form.taskDue}
              onChange={(e) => setForm({ ...form, taskDue: e.target.value })}
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-500 focus:outline-none"
            />
          </div>
        </div>

        <PhotoUploadZone
          patientId={targetPatientId}
          category="care_plan"
          attachments={attachments}
          onChange={setAttachments}
          label="Upload Care Instructions or Discharge Sheet Photo"
        />

        <div className="flex justify-end">
          <button
            type="submit"
            disabled={saving}
            className="rounded-xl bg-gradient-to-r from-teal-600 to-sky-600 px-5 py-2.5 text-xs font-semibold text-white shadow-xs hover:opacity-95 disabled:opacity-60"
          >
            {saving ? t('saving') : t('createPlanBtn')}
          </button>
        </div>
      </form>

      {plans.length === 0 ? (
        <EmptyState
          icon={ClipboardList}
          title="No care plans yet"
          description="Create a care plan above with optional follow-up tasks and instruction photos."
        />
      ) : (
        <div className="space-y-4">
          {plans.map((plan) => {
            const followUps = details[plan.id] || []
            return (
              <div
                key={plan.id}
                className="rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <h3 className="text-base font-bold text-slate-900">{plan.title}</h3>
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold uppercase ${
                          plan.status === 'active'
                            ? 'bg-sky-50 text-sky-700'
                            : plan.status === 'completed'
                            ? 'bg-emerald-50 text-emerald-700'
                            : 'bg-slate-100 text-slate-600'
                        }`}
                      >
                        {plan.status}
                      </span>
                    </div>
                    {plan.description && (
                      <p className="mt-1 text-xs text-slate-600">{plan.description}</p>
                    )}
                  </div>
                  {plan.status === 'active' && (
                    <div className="flex gap-2">
                      <button
                        type="button"
                        onClick={() => updatePlanStatus(plan.id, 'completed')}
                        className="inline-flex items-center gap-1 rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-1.5 text-xs font-semibold text-emerald-700 hover:bg-emerald-100"
                      >
                        <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                        {t('completePlanBtn')}
                      </button>
                      <button
                        type="button"
                        onClick={() => updatePlanStatus(plan.id, 'archived')}
                        className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100"
                      >
                        {t('archiveBtn')}
                      </button>
                    </div>
                  )}
                </div>

                {followUps.length > 0 && (
                  <ul className="mt-4 divide-y divide-slate-100 rounded-xl border border-slate-100 bg-slate-50 px-3">
                    {followUps.map((task) => (
                      <li
                        key={task.id}
                        className="flex flex-wrap items-center justify-between gap-2 py-2.5 text-xs"
                      >
                        <div>
                          <p className="font-semibold text-slate-800">{task.title}</p>
                          <p className="text-slate-500">
                            Due {new Date(task.due_at).toLocaleString()} ({task.status})
                          </p>
                        </div>
                        <div className="flex gap-1.5">
                          {task.status === 'pending' ? (
                            <>
                              <button
                                type="button"
                                onClick={() => updateFollowUp(plan.id, task.id, 'completed')}
                                className="rounded-md bg-emerald-600 px-2.5 py-1 font-medium text-white hover:bg-emerald-700"
                              >
                                {t('complete')}
                              </button>
                              <button
                                type="button"
                                onClick={() => updateFollowUp(plan.id, task.id, 'cancelled')}
                                className="rounded-md border border-slate-300 bg-white px-2.5 py-1 font-medium text-slate-700 hover:bg-slate-100"
                              >
                                {t('cancel')}
                              </button>
                            </>
                          ) : (
                            <button
                              type="button"
                              onClick={() => updateFollowUp(plan.id, task.id, 'pending')}
                              className="rounded-md border border-slate-300 bg-white px-2.5 py-1 font-medium text-slate-700 hover:bg-slate-100"
                            >
                              {t('reopenBtn')}
                            </button>
                          )}
                        </div>
                      </li>
                    ))}
                  </ul>
                )}

                {plan.attachments && plan.attachments.length > 0 && (
                  <div className="mt-3 border-t border-slate-100 pt-3">
                    <AttachmentGallery attachments={plan.attachments} />
                  </div>
                )}
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}

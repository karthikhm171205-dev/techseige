import { useCallback, useEffect, useState } from 'react'
import {
  Eye,
  EyeOff,
  FileHeart,
  History,
  Lock,
  Plus,
  Stethoscope,
  Trash2,
  Volume2,
} from 'lucide-react'
import api, { getErrorMessage } from '../api/client'
import { useAuth } from '../context/AuthContext'
import { useLanguage } from '../context/LanguageContext'
import { AttachmentGallery, PhotoUploadZone } from '../components/PhotoUploadZone'
import {
  EmptyState,
  ErrorBanner,
  InfoBanner,
  LoadingState,
  SuccessBanner,
} from '../components/StatusFeedback'

const REPORT_TYPES = [
  { value: 'lab', label: 'Lab Result' },
  { value: 'imaging', label: 'Imaging / X-Ray / Scan' },
  { value: 'clinical_note', label: 'Clinical Note' },
  { value: 'discharge_summary', label: 'Discharge Summary' },
  { value: 'vitals', label: 'Vitals Chart' },
  { value: 'other', label: 'Other Document' },
]

export default function ReportsPage() {
  const { user, selectedPatientId } = useAuth()
  const { speak, t } = useLanguage()
  const targetPatientId = user?.role === 'patient' ? user?.id : selectedPatientId

  const [reports, setReports] = useState([])
  const [accessLogs, setAccessLogs] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [attachments, setAttachments] = useState([])
  const [form, setForm] = useState({
    title: '',
    report_type: 'lab',
    summary: '',
    findings: '',
    clinician_name: '',
    facility: '',
    caregiver_visible: true,
  })

  const loadReports = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const query = targetPatientId ? `?patient_id=${targetPatientId}` : ''
      const { data } = await api.get(`/reports${query}`)
      setReports(data.reports || [])
      if (user?.role === 'patient' || user?.role === 'doctor') {
        const logUrl = targetPatientId
          ? `/reports/access-logs?patient_id=${targetPatientId}&unique=1`
          : '/reports/access-logs?unique=1'
        const logRes = await api.get(logUrl)
        setAccessLogs(logRes.data.access_logs || [])
      }
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to load medical reports'))
    } finally {
      setLoading(false)
    }
  }, [targetPatientId, user?.role])

  useEffect(() => {
    loadReports()
  }, [loadReports])

  const handleCreate = async (e) => {
    e.preventDefault()
    setError('')
    setSuccess('')
    if (!targetPatientId) {
      setError('Select a patient chart first.')
      return
    }
    try {
      setSubmitting(true)
      await api.post('/reports', {
        patient_id: targetPatientId,
        title: form.title.trim(),
        report_type: form.report_type,
        summary: form.summary.trim(),
        findings: form.findings.trim() || undefined,
        clinician_name: form.clinician_name.trim() || undefined,
        facility: form.facility.trim() || undefined,
        caregiver_visible: form.caregiver_visible,
        attachments,
        timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC',
      })
      setForm({
        title: '',
        report_type: 'lab',
        summary: '',
        findings: '',
        clinician_name: '',
        facility: '',
        caregiver_visible: true,
      })
      setAttachments([])
      setSuccess('Medical report and attached photos saved.')
      await loadReports()
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to create report'))
    } finally {
      setSubmitting(false)
    }
  }

  const toggleCaregiverVisibility = async (report) => {
    setError('')
    setSuccess('')
    try {
      await api.put(`/reports/${report.id}`, {
        caregiver_visible: !report.caregiver_visible,
      })
      setSuccess(
        !report.caregiver_visible
          ? 'Report is now visible to approved caregivers.'
          : 'Report hidden from caregivers (doctors retain direct clinical access).'
      )
      await loadReports()
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to update report visibility'))
    }
  }

  const handleDelete = async (reportId) => {
    setError('')
    setSuccess('')
    try {
      await api.delete(`/reports/${reportId}`)
      setSuccess('Report deleted.')
      await loadReports()
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to delete report'))
    }
  }

  if (loading) return <LoadingState label="Loading hospital reports and scan photos..." />

  if (!targetPatientId && reports.length === 0) {
    return (
      <EmptyState
        icon={FileHeart}
        title="No accessible patient chart selected"
        description={
          user?.role === 'caregiver'
            ? 'You need explicit patient approval before viewing any patient reports or scan photos.'
            : 'Select a patient chart from the directory or top bar to inspect reports.'
        }
      />
    )
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">{t('reportsTitle')}</h1>
        <p className="text-sm text-slate-600">
          {user?.role === 'doctor'
            ? t('reportsDoctorSub')
            : user?.role === 'caregiver'
            ? t('reportsCaregiverSub')
            : t('reportsPatientSub')}
        </p>
      </div>

      {user?.role === 'doctor' && (
        <InfoBanner title="Direct Doctor Override Active" tone="teal">
          <span className="inline-flex items-center gap-1.5">
            <Stethoscope className="h-3.5 w-3.5" aria-hidden="true" />
            You are viewing all reports and uploaded scan photos for this patient without prior
            patient permission—including reports restricted from caregivers.
          </span>
        </InfoBanner>
      )}

      {user?.role === 'caregiver' && (
        <InfoBanner title="Caregiver Visibility Filter" tone="amber">
          You have active caregiver approval for this patient. Reports marked private from
          caregivers (and their photos) are hidden from this view and visible only to the patient
          and doctors.
        </InfoBanner>
      )}

      <ErrorBanner message={error} onDismiss={() => setError('')} />
      <SuccessBanner message={success} onDismiss={() => setSuccess('')} />

      <form
        onSubmit={handleCreate}
        className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-2xs"
      >
        <div className="flex items-center gap-2">
          <Plus className="h-4 w-4 text-teal-600" aria-hidden="true" />
          <h2 className="text-sm font-bold text-slate-900">
            {t('uploadReportHeading')}
          </h2>
        </div>

        <div className="grid gap-3 sm:grid-cols-2">
          <div>
            <label htmlFor="rep-title" className="mb-1 block text-xs font-semibold text-slate-700">
              {t('reportTitleLabel')} *
            </label>
            <input
              id="rep-title"
              type="text"
              required
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
              placeholder="e.g. Complete Blood Count / Chest X-Ray"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-500 focus:outline-none"
            />
          </div>

          <div>
            <label htmlFor="rep-type" className="mb-1 block text-xs font-semibold text-slate-700">
              {t('reportTypeLabel')}
            </label>
            <select
              id="rep-type"
              value={form.report_type}
              onChange={(e) => setForm({ ...form, report_type: e.target.value })}
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-500 focus:outline-none"
            >
              {REPORT_TYPES.map((t) => (
                <option key={t.value} value={t.value}>
                  {t.label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="rep-clinician" className="mb-1 block text-xs font-semibold text-slate-700">
              {t('clinicianLabel')}
            </label>
            <input
              id="rep-clinician"
              type="text"
              value={form.clinician_name}
              onChange={(e) => setForm({ ...form, clinician_name: e.target.value })}
              placeholder="Dr. Synthetic"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-500 focus:outline-none"
            />
          </div>

          <div>
            <label htmlFor="rep-facility" className="mb-1 block text-xs font-semibold text-slate-700">
              {t('facilityLabel')}
            </label>
            <input
              id="rep-facility"
              type="text"
              value={form.facility}
              onChange={(e) => setForm({ ...form, facility: e.target.value })}
              placeholder="City General Hospital"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-500 focus:outline-none"
            />
          </div>
        </div>

        <div>
          <label htmlFor="rep-summary" className="mb-1 block text-xs font-semibold text-slate-700">
            {t('summaryLabel')} *
          </label>
          <textarea
            id="rep-summary"
            rows={2}
            required
            value={form.summary}
            onChange={(e) => setForm({ ...form, summary: e.target.value })}
            placeholder="Describe what this report or uploaded photo shows..."
            className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-500 focus:outline-none"
          />
        </div>

        <div>
          <label htmlFor="rep-findings" className="mb-1 block text-xs font-semibold text-slate-700">
            {t('findingsLabel')}
          </label>
          <textarea
            id="rep-findings"
            rows={2}
            value={form.findings}
            onChange={(e) => setForm({ ...form, findings: e.target.value })}
            placeholder="Lab values, observations, or discharge instructions..."
            className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-500 focus:outline-none"
          />
        </div>

        <PhotoUploadZone
          patientId={targetPatientId}
          category="report"
          attachments={attachments}
          onChange={setAttachments}
          label="Upload Photos of Lab Reports, Scans, or Discharge Papers"
        />

        {user?.role !== 'caregiver' && (
          <label className="flex items-center gap-2.5 text-xs font-medium text-slate-700">
            <input
              type="checkbox"
              checked={form.caregiver_visible}
              onChange={(e) => setForm({ ...form, caregiver_visible: e.target.checked })}
              className="h-4 w-4 rounded border-slate-300 text-teal-600"
            />
            <span>{t('caregiverVisibleCheckbox')}</span>
          </label>
        )}

        <div className="flex justify-end">
          <button
            type="submit"
            disabled={submitting}
            className="rounded-xl bg-gradient-to-r from-teal-600 to-sky-600 px-5 py-2.5 text-xs font-semibold text-white shadow-xs hover:opacity-95 disabled:opacity-60"
          >
            {submitting ? t('saving') : t('saveReportBtn')}
          </button>
        </div>
      </form>

      {reports.length === 0 ? (
        <EmptyState
          icon={FileHeart}
          title="No medical reports recorded"
          description="Upload a medical report photo and summary above to build your clinical record."
        />
      ) : (
        <div className="space-y-4">
          {reports.map((report) => (
            <article
              key={report.id}
              className="rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs"
            >
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h3 className="text-base font-bold text-slate-900">{report.title}</h3>
                    <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-semibold uppercase text-slate-700">
                      {report.report_type.replace('_', ' ')}
                    </span>
                    {report.caregiver_visible ? (
                      <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 text-[11px] font-medium text-emerald-700">
                        <Eye className="h-3 w-3" aria-hidden="true" />
                        {t('caregiverVisibleTag')}
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 rounded-full bg-sky-50 px-2.5 py-0.5 text-[11px] font-medium text-sky-800">
                        <Lock className="h-3 w-3" aria-hidden="true" />
                        {t('doctorOnlyTag')}
                      </span>
                    )}
                  </div>
                  <p className="mt-1 text-xs text-slate-500">
                    Recorded {new Date(report.recorded_at).toLocaleString()}
                    {report.clinician_name ? ` • ${report.clinician_name}` : ''}
                    {report.facility ? ` • ${report.facility}` : ''}
                  </p>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <button
                    type="button"
                    onClick={() =>
                      speak(`${report.title}. Summary: ${report.summary}. ${report.findings || ''}`)
                    }
                    className="inline-flex items-center gap-1 rounded-lg border border-sky-200 bg-sky-50 px-2.5 py-1.5 text-xs font-semibold text-sky-800 hover:bg-sky-100"
                  >
                    <Volume2 className="h-3.5 w-3.5" aria-hidden="true" />
                    {t('listen')}
                  </button>
                  {(user?.role === 'patient' || user?.role === 'doctor') && (
                    <>
                      <button
                        type="button"
                        onClick={() => toggleCaregiverVisibility(report)}
                        className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100"
                      >
                        {report.caregiver_visible ? (
                          <>
                            <EyeOff className="h-3.5 w-3.5" aria-hidden="true" />
                            {t('hideFromCaregivers')}
                          </>
                        ) : (
                          <>
                            <Eye className="h-3.5 w-3.5" aria-hidden="true" />
                            {t('shareWithCaregivers')}
                          </>
                        )}
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDelete(report.id)}
                        className="rounded-lg border border-rose-200 p-1.5 text-rose-600 hover:bg-rose-50"
                        aria-label={`Delete ${report.title}`}
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </>
                  )}
                </div>
              </div>

              <p className="mt-3 text-sm text-slate-800">{report.summary}</p>
              {report.findings && (
                <div className="mt-3 rounded-xl bg-slate-50 p-3 text-xs text-slate-700">
                  <span className="font-semibold">Findings: </span>
                  {report.findings}
                </div>
              )}

              {report.attachments && report.attachments.length > 0 && (
                <div className="mt-4 border-t border-slate-100 pt-3">
                  <p className="mb-2 text-xs font-bold text-slate-700">
                    {t('attachedPhotosTitle')} ({report.attachments.length})
                  </p>
                  <AttachmentGallery attachments={report.attachments} />
                </div>
              )}
            </article>
          ))}
        </div>
      )}

      {(user?.role === 'patient' || user?.role === 'doctor') && (
        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs">
          <div className="mb-3 flex items-center gap-2">
            <History className="h-4 w-4 text-sky-600" aria-hidden="true" />
            <h2 className="text-sm font-bold text-slate-900">
              {t('auditLogTitle')} ({accessLogs.length})
            </h2>
          </div>
          {accessLogs.length === 0 ? (
            <p className="text-xs text-slate-500">
              No direct doctor accesses have been recorded for this patient yet.
            </p>
          ) : (
            <ul className="divide-y divide-slate-100 text-xs">
              {accessLogs.map((log) => (
                <li key={log.id} className="flex flex-wrap items-center justify-between gap-2 py-2.5">
                  <div>
                    <span className="font-semibold text-slate-900">
                      {log.accessor_name || 'Doctor'} ({log.accessor_email || log.accessor_role})
                    </span>
                    {log.patient_name && (
                      <span className="ml-2 text-slate-600">• {log.patient_name}</span>
                    )}
                    <span className="ml-2 rounded-full bg-sky-50 px-2 py-0.5 text-[10px] font-semibold text-sky-700">
                      {log.access_mode}
                    </span>
                    {log.access_count > 1 && (
                      <span className="ml-2 rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-semibold text-slate-700">
                        {log.access_count}× views
                      </span>
                    )}
                    {log.reason && (
                      <p className="mt-0.5 text-slate-500">
                        {log.reason} ({log.resource_type})
                      </p>
                    )}
                  </div>
                  <span className="text-slate-400">
                    {new Date(log.accessed_at).toLocaleString()}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </section>
      )}
    </div>
  )
}

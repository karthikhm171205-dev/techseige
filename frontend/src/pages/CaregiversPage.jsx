import { useCallback, useEffect, useState } from 'react'
import { ShieldCheck, ShieldOff, Stethoscope, UserCheck, UserPlus } from 'lucide-react'
import api, { getErrorMessage } from '../api/client'
import { useAuth } from '../context/AuthContext'
import {
  EmptyState,
  ErrorBanner,
  InfoBanner,
  LoadingState,
  SuccessBanner,
} from '../components/StatusFeedback'

export default function CaregiversPage() {
  const { user } = useAuth()
  const [caregivers, setCaregivers] = useState([])
  const [identifier, setIdentifier] = useState('')
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const loadCaregivers = useCallback(async () => {
    if (user?.role !== 'patient') {
      setLoading(false)
      return
    }
    setLoading(true)
    setError('')
    try {
      const { data } = await api.get('/caregivers')
      setCaregivers(data.caregivers || [])
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to load authorized caregivers'))
    } finally {
      setLoading(false)
    }
  }, [user?.role])

  useEffect(() => {
    loadCaregivers()
  }, [loadCaregivers])

  const handleAuthorize = async (e) => {
    e.preventDefault()
    setError('')
    setSuccess('')
    const trimmed = identifier.trim()
    if (!trimmed) {
      setError('Enter the caregiver’s email address or user ID.')
      return
    }
    const payload = trimmed.includes('@')
      ? { caregiver_email: trimmed }
      : { caregiver_id: trimmed }

    try {
      setSubmitting(true)
      await api.post('/caregivers', payload)
      setIdentifier('')
      setSuccess('Caregiver authorized! They can now view your profile and caregiver-visible reports.')
      await loadCaregivers()
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to authorize caregiver'))
    } finally {
      setSubmitting(false)
    }
  }

  const handleRevoke = async (caregiver) => {
    setError('')
    setSuccess('')
    try {
      await api.post('/caregivers/revoke', { caregiver_id: caregiver.caregiver_id })
      setSuccess(`Access immediately revoked for ${caregiver.full_name || caregiver.email}.`)
      await loadCaregivers()
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to revoke caregiver access'))
    }
  }

  if (user?.role !== 'patient') {
    return (
      <EmptyState
        icon={ShieldCheck}
        title="Patient-only management"
        description="Only patient accounts can approve or revoke caregiver access links. Doctors automatically receive direct clinical access without patient permission."
      />
    )
  }

  if (loading) return <LoadingState label="Loading caregiver permissions..." />

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Caregiver Access Management</h1>
        <p className="text-sm text-slate-600">
          Approve caregivers to coordinate your daily care, or revoke their access immediately.
        </p>
      </div>

      <InfoBanner title="How Caregiver vs. Doctor Access Works" tone="sky">
        <span className="inline-flex items-center gap-1.5">
          <Stethoscope className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
          Caregivers require your explicit approval below and can be revoked anytime. Registered
          doctors do not require approval here—they have direct clinical access to your profile
          and reports so critical health issues are never hidden.
        </span>
      </InfoBanner>

      <ErrorBanner message={error} onDismiss={() => setError('')} />
      <SuccessBanner message={success} onDismiss={() => setSuccess('')} />

      <form
        onSubmit={handleAuthorize}
        className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs"
      >
        <h2 className="mb-3 flex items-center gap-2 text-sm font-bold text-slate-900">
          <UserPlus className="h-4 w-4 text-teal-600" aria-hidden="true" />
          Approve a Caregiver
        </h2>
        <div className="flex flex-col gap-3 sm:flex-row">
          <input
            type="text"
            value={identifier}
            onChange={(e) => setIdentifier(e.target.value)}
            placeholder="Caregiver email (e.g. caregiver@example.test) or user ID"
            aria-label="Caregiver email or user ID"
            className="flex-1 rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-500 focus:outline-none"
          />
          <button
            type="submit"
            disabled={submitting}
            className="rounded-xl bg-teal-600 px-5 py-2 text-sm font-semibold text-white hover:bg-teal-700 disabled:opacity-60"
          >
            {submitting ? 'Authorizing...' : 'Grant Access'}
          </button>
        </div>
      </form>

      {caregivers.length === 0 ? (
        <EmptyState
          icon={UserCheck}
          title="No active caregivers"
          description="Approve a caregiver above using their registered CareBridge email or user ID."
        />
      ) : (
        <div className="space-y-3">
          {caregivers.map((cg) => (
            <div
              key={cg.link_id}
              className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-xs"
            >
              <div>
                <p className="text-sm font-bold text-slate-900">{cg.full_name}</p>
                <p className="text-xs text-slate-500">{cg.email}</p>
                {cg.granted_at && (
                  <p className="mt-1 text-[11px] text-slate-400">
                    Approved on {new Date(cg.granted_at).toLocaleString()}
                  </p>
                )}
              </div>
              <button
                type="button"
                onClick={() => handleRevoke(cg)}
                className="inline-flex items-center gap-1.5 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2 text-xs font-semibold text-rose-700 hover:bg-rose-100"
              >
                <ShieldOff className="h-3.5 w-3.5" aria-hidden="true" />
                Revoke Access
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}


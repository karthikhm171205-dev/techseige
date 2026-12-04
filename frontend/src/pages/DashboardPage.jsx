import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Activity,
  Bell,
  Calendar,
  Camera,
  ClipboardList,
  Eye,
  FileHeart,
  Pill,
  Search,
  ShieldAlert,
  Stethoscope,
  UserCheck,
} from 'lucide-react'
import api, { getErrorMessage } from '../api/client'
import { useAuth } from '../context/AuthContext'
import {
  EmptyState,
  ErrorBanner,
  InfoBanner,
  LoadingState,
} from '../components/StatusFeedback'

export default function DashboardPage() {
  const { user, selectedPatientId, selectPatient } = useAuth()
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [stats, setStats] = useState({
    patients: [],
    directory: [],
    medications: 0,
    appointments: 0,
    carePlans: 0,
    reports: 0,
    caregivers: 0,
    reminders: [],
    accessLogs: [],
  })
  const [search, setSearch] = useState('')

  useEffect(() => {
    let active = true
    async function load() {
      if (!user) return
      setLoading(true)
      setError('')
      try {
        if (user.role === 'doctor') {
          const [dirRes, logsRes] = await Promise.all([
            api.get('/patients/directory'),
            api.get('/reports/access-logs'),
          ])
          if (!active) return
          const directory = dirRes.data.patients || []
          const targetId = selectedPatientId || (directory[0]?.patient_id ?? '')
          if (!selectedPatientId && targetId) selectPatient(targetId)

          let reportCount = 0
          let medCount = 0
          let apptCount = 0
          let planCount = 0
          if (targetId) {
            const [rep, med, appt, plan] = await Promise.all([
              api.get(`/reports?patient_id=${targetId}`),
              api.get(`/medications?patient_id=${targetId}`),
              api.get(`/appointments?patient_id=${targetId}`),
              api.get(`/care-plans?patient_id=${targetId}`),
            ])
            if (!active) return
            reportCount = rep.data.count || 0
            medCount = med.data.count || 0
            apptCount = appt.data.count || 0
            planCount = plan.data.count || 0
          }
          setStats({
            patients: directory,
            directory,
            medications: medCount,
            appointments: apptCount,
            carePlans: planCount,
            reports: reportCount,
            caregivers: 0,
            reminders: [],
            accessLogs: logsRes.data.access_logs || [],
          })
        } else {
          const patientQuery =
            user.role === 'caregiver' && selectedPatientId
              ? `?patient_id=${selectedPatientId}`
              : ''
          const [patientsRes, medsRes, apptsRes, plansRes, reportsRes, evalRes] =
            await Promise.all([
              api.get('/patients'),
              api.get(`/medications${patientQuery}`),
              api.get(`/appointments${patientQuery}`),
              api.get(`/care-plans${patientQuery}`),
              api.get(`/reports${patientQuery}`),
              api.post(
                '/notifications/evaluate',
                patientQuery ? { patient_id: selectedPatientId } : {}
              ),
            ])
          if (!active) return
          let caregiverCount = 0
          let accessLogs = []
          if (user.role === 'patient') {
            const [cgRes, logsRes] = await Promise.all([
              api.get('/caregivers'),
              api.get('/reports/access-logs'),
            ])
            if (!active) return
            caregiverCount = cgRes.data.count || 0
            accessLogs = logsRes.data.access_logs || []
          }
          setStats({
            patients: patientsRes.data.patients || [],
            directory: [],
            medications: medsRes.data.count || 0,
            appointments: apptsRes.data.count || 0,
            carePlans: plansRes.data.count || 0,
            reports: reportsRes.data.count || 0,
            caregivers: caregiverCount,
            reminders: evalRes.data.reminders || [],
            accessLogs,
          })
        }
      } catch (err) {
        if (active) setError(getErrorMessage(err, 'Failed to load clinical dashboard'))
      } finally {
        if (active) setLoading(false)
      }
    }
    load()
    return () => {
      active = false
    }
  }, [user, selectedPatientId, selectPatient])

  if (loading) return <LoadingState label="Loading hospital clinical workspace..." />

  const filteredDirectory = stats.directory.filter((p) => {
    const q = search.trim().toLowerCase()
    if (!q) return true
    return (
      (p.full_name || '').toLowerCase().includes(q) ||
      (p.email || '').toLowerCase().includes(q)
    )
  })

  const cards = [
    {
      label: 'Reports & Scans',
      value: stats.reports,
      to: '/reports',
      icon: FileHeart,
      color: 'text-sky-700 bg-sky-50 border-sky-200',
    },
    {
      label: 'Medications',
      value: stats.medications,
      to: '/medications',
      icon: Pill,
      color: 'text-teal-700 bg-teal-50 border-teal-200',
    },
    {
      label: 'Appointments',
      value: stats.appointments,
      to: '/appointments',
      icon: Calendar,
      color: 'text-indigo-700 bg-indigo-50 border-indigo-200',
    },
    {
      label: 'Care Plans',
      value: stats.carePlans,
      to: '/care-plans',
      icon: ClipboardList,
      color: 'text-amber-700 bg-amber-50 border-amber-200',
    },
  ]

  return (
    <div className="space-y-6">
      <div className="rounded-2xl border border-teal-100 bg-gradient-to-r from-teal-700 via-teal-600 to-sky-700 p-6 text-white shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-2 rounded-full bg-white/15 px-3 py-1 text-[11px] font-bold uppercase tracking-wider">
              <Activity className="h-3.5 w-3.5" aria-hidden="true" />
              <span>
                {user?.role === 'doctor'
                  ? 'Attending Physician Station'
                  : user?.role === 'caregiver'
                  ? 'Caregiver Coordination Desk'
                  : 'Patient Care Station'}
              </span>
            </div>
            <h1 className="mt-2 text-2xl font-extrabold">
              Welcome, {user?.full_name || user?.name}
            </h1>
            <p className="mt-1 max-w-2xl text-xs text-teal-50/90">
              {user?.role === 'doctor'
                ? 'Direct clinical access enabled—inspect any patient chart, lab report photos, and medication records immediately without waiting for patient approval.'
                : user?.role === 'caregiver'
                ? 'Coordinate schedules and view shared report photos for patients who explicitly authorized your access.'
                : 'Upload photos of lab reports and medicine bottles, track hospital visits, and manage caregiver permissions.'}
            </p>
          </div>

          <div className="flex flex-wrap gap-2">
            <Link
              to="/reports"
              className="inline-flex items-center gap-1.5 rounded-xl bg-white px-3.5 py-2 text-xs font-bold text-teal-800 shadow-xs hover:bg-teal-50"
            >
              <Camera className="h-3.5 w-3.5" aria-hidden="true" />
              Upload Report Photo
            </Link>
            <Link
              to="/medications"
              className="inline-flex items-center gap-1.5 rounded-xl border border-white/30 bg-white/10 px-3.5 py-2 text-xs font-bold text-white hover:bg-white/20"
            >
              <Pill className="h-3.5 w-3.5" aria-hidden="true" />
              Medication Photos
            </Link>
            {user?.role === 'patient' && (
              <Link
                to="/caregivers"
                className="inline-flex items-center gap-1.5 rounded-xl border border-white/30 bg-white/10 px-3.5 py-2 text-xs font-bold text-white hover:bg-white/20"
              >
                <UserCheck className="h-3.5 w-3.5" aria-hidden="true" />
                Caregivers ({stats.caregivers})
              </Link>
            )}
          </div>
        </div>
      </div>

      <ErrorBanner message={error} onDismiss={() => setError('')} />

      {user?.role === 'doctor' && (
        <InfoBanner title="Direct Doctor Override Active" tone="teal">
          As a registered doctor, you can open any patient&apos;s chart, uploaded scan photos, and
          restricted reports immediately without prior patient permission. Direct views are logged
          in the Clinical Audit Log.
        </InfoBanner>
      )}

      {user?.role === 'caregiver' && stats.patients.length === 0 && (
        <EmptyState
          icon={ShieldAlert}
          title="No approved patients yet"
          description="Caregivers require explicit patient approval before viewing charts or report photos. Ask a patient to approve your email from their Caregiver Access page."
        />
      )}

      {user?.role === 'patient' && stats.patients.length === 0 && (
        <InfoBanner title="Set up your Patient Chart" tone="amber">
          You haven&apos;t created your patient chart yet.{' '}
          <Link to="/profile" className="font-semibold underline">
            Complete your chart now
          </Link>{' '}
          with blood group, allergies, and medical ID photos.
        </InfoBanner>
      )}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {cards.map((card) => {
          const Icon = card.icon
          return (
            <Link
              key={card.label}
              to={card.to}
              className="group rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs transition hover:border-teal-300 hover:shadow-md"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold uppercase tracking-wide text-slate-500">
                  {card.label}
                </span>
                <div className={`rounded-xl border p-2 ${card.color}`}>
                  <Icon className="h-4 w-4" aria-hidden="true" />
                </div>
              </div>
              <p className="mt-3 text-3xl font-extrabold text-slate-900">{card.value}</p>
              <p className="mt-1 text-xs font-semibold text-teal-700 group-hover:underline">
                Open {card.label.toLowerCase()} →
              </p>
            </Link>
          )
        })}
      </div>

      {user?.role === 'doctor' && (
        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <Stethoscope className="h-5 w-5 text-sky-600" aria-hidden="true" />
              <h2 className="text-base font-bold text-slate-900">
                Hospital Patient Directory ({filteredDirectory.length})
              </h2>
            </div>
            <div className="relative w-full sm:w-64">
              <Search
                className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400"
                aria-hidden="true"
              />
              <input
                type="search"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search patient charts..."
                aria-label="Search patient charts"
                className="w-full rounded-xl border border-slate-300 py-1.5 pl-9 pr-3 text-xs focus:border-teal-500 focus:outline-none"
              />
            </div>
          </div>

          {filteredDirectory.length === 0 ? (
            <EmptyState
              icon={Stethoscope}
              title="No matching patient charts"
              description="Registered patients appear here automatically for direct clinical access."
            />
          ) : (
            <div className="grid gap-3 md:grid-cols-2">
              {filteredDirectory.map((patient) => {
                const isSelected = patient.patient_id === selectedPatientId
                return (
                  <div
                    key={patient.patient_id}
                    className={`flex items-center justify-between rounded-xl border p-4 transition ${
                      isSelected
                        ? 'border-sky-400 bg-sky-50/50'
                        : 'border-slate-200 bg-white hover:border-slate-300'
                    }`}
                  >
                    <div>
                      <p className="text-sm font-bold text-slate-900">{patient.full_name}</p>
                      <p className="text-xs text-slate-500">{patient.email}</p>
                      <div className="mt-1.5 flex flex-wrap gap-1.5">
                        <span className="rounded-full bg-sky-100 px-2 py-0.5 text-[11px] font-semibold text-sky-800">
                          Direct Clinical Access
                        </span>
                        {patient.blood_group && patient.blood_group !== 'unknown' && (
                          <span className="rounded-full bg-rose-50 px-2 py-0.5 text-[11px] font-semibold text-rose-700">
                            {patient.blood_group}
                          </span>
                        )}
                        {patient.allergies && patient.allergies.length > 0 && (
                          <span className="rounded-full bg-amber-50 px-2 py-0.5 text-[11px] font-semibold text-amber-800">
                            Allergy: {patient.allergies[0]}
                          </span>
                        )}
                      </div>
                    </div>
                    <div className="flex flex-col gap-1.5">
                      <button
                        type="button"
                        onClick={() => selectPatient(patient.patient_id)}
                        className={`rounded-lg px-3 py-1.5 text-xs font-semibold ${
                          isSelected
                            ? 'bg-sky-600 text-white'
                            : 'border border-slate-300 text-slate-700 hover:bg-slate-100'
                        }`}
                      >
                        {isSelected ? 'Active Chart' : 'Select Chart'}
                      </button>
                      <Link
                        to="/reports"
                        onClick={() => selectPatient(patient.patient_id)}
                        className="inline-flex items-center justify-center gap-1 rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-800"
                      >
                        <Eye className="h-3.5 w-3.5" aria-hidden="true" />
                        Reports &amp; Scans
                      </Link>
                    </div>
                  </div>
                )
              })}
            </div>
          )}
        </section>
      )}

      {user?.role !== 'doctor' && (
        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs">
          <div className="mb-3 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Bell className="h-5 w-5 text-teal-600" aria-hidden="true" />
              <h2 className="text-base font-bold text-slate-900">
                Ward Alerts &amp; Dose Timeline ({stats.reminders.length})
              </h2>
            </div>
            <Link to="/notifications" className="text-xs font-semibold text-teal-700 hover:underline">
              Open alert center
            </Link>
          </div>
          {stats.reminders.length === 0 ? (
            <p className="text-xs text-slate-500">
              No upcoming, due, or overdue reminders within the 24-hour window.
            </p>
          ) : (
            <ul className="divide-y divide-slate-100">
              {stats.reminders.slice(0, 5).map((item, idx) => (
                <li key={`${item.related_id}-${idx}`} className="flex items-center justify-between py-2.5 text-xs">
                  <div>
                    <p className="font-semibold text-slate-800">{item.title}</p>
                    <p className="text-slate-500">{item.message}</p>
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
      )}

      {(user?.role === 'patient' || user?.role === 'doctor') && stats.accessLogs.length > 0 && (
        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-base font-bold text-slate-900">
              Clinical Direct-Access Audit Log
            </h2>
            <Link to="/reports" className="text-xs font-semibold text-teal-700 hover:underline">
              Inspect in Reports
            </Link>
          </div>
          <ul className="divide-y divide-slate-100 text-xs">
            {stats.accessLogs.slice(0, 4).map((log) => (
              <li key={log.id} className="flex flex-wrap items-center justify-between gap-2 py-2">
                <div>
                  <span className="font-semibold text-slate-800">
                    {log.accessor_name || 'Doctor'}
                  </span>{' '}
                  <span className="text-slate-500">
                    ({log.accessor_role}) accessed {log.resource_type}
                  </span>
                </div>
                <span className="text-slate-400">
                  {new Date(log.accessed_at).toLocaleString()}
                </span>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  )
}

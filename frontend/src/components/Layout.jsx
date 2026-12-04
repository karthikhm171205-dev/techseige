import { useEffect, useState } from 'react'
import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import {
  Bell,
  Calendar,
  ClipboardList,
  FileHeart,
  HeartPulse,
  LayoutDashboard,
  LogOut,
  Menu,
  Pill,
  ShieldCheck,
  Stethoscope,
  UserCheck,
  UserCircle,
  X,
} from 'lucide-react'
import api from '../api/client'
import { useAuth } from '../context/AuthContext'

export default function Layout() {
  const { user, logout, selectedPatientId, selectPatient } = useAuth()
  const navigate = useNavigate()
  const [menuOpen, setMenuOpen] = useState(false)
  const [patients, setPatients] = useState([])

  useEffect(() => {
    let active = true
    async function loadAccessiblePatients() {
      if (!user || user.role === 'patient') return
      try {
        if (user.role === 'doctor') {
          const { data } = await api.get('/patients/directory')
          if (!active) return
          const list = data.patients || []
          setPatients(list)
          if (!selectedPatientId && list.length > 0) {
            selectPatient(list[0].patient_id)
          }
        } else {
          const { data } = await api.get('/patients')
          if (!active) return
          const list = data.patients || []
          setPatients(list)
          if (!selectedPatientId && list.length > 0) {
            selectPatient(list[0].patient_id)
          }
        }
      } catch {
        if (active) setPatients([])
      }
    }
    loadAccessiblePatients()
    return () => {
      active = false
    }
  }, [user, selectedPatientId, selectPatient])

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  const navItems = [
    { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { to: '/profile', label: 'Patient Profile', icon: UserCircle },
    { to: '/reports', label: 'Medical Reports', icon: FileHeart },
    { to: '/medications', label: 'Medications', icon: Pill },
    { to: '/appointments', label: 'Appointments', icon: Calendar },
    { to: '/care-plans', label: 'Care Plans', icon: ClipboardList },
    { to: '/notifications', label: 'Notifications', icon: Bell },
  ]

  if (user?.role === 'patient') {
    navItems.splice(3, 0, {
      to: '/caregivers',
      label: 'Caregiver Access',
      icon: UserCheck,
    })
  }

  const roleBadge =
    user?.role === 'doctor'
      ? {
          label: 'Doctor • Direct Access',
          cls: 'bg-indigo-100 text-indigo-800 border-indigo-200',
          icon: Stethoscope,
        }
      : user?.role === 'caregiver'
      ? {
          label: 'Caregiver • Approval Required',
          cls: 'bg-amber-100 text-amber-800 border-amber-200',
          icon: ShieldCheck,
        }
      : {
          label: 'Patient',
          cls: 'bg-teal-100 text-teal-800 border-teal-200',
          icon: HeartPulse,
        }

  const RoleIcon = roleBadge.icon

  return (
    <div className="min-h-screen flex flex-col bg-slate-50">
      <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMenuOpen((prev) => !prev)}
              className="rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
              aria-label={menuOpen ? 'Close navigation menu' : 'Open navigation menu'}
              aria-expanded={menuOpen}
            >
              {menuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
            <NavLink to="/dashboard" className="flex items-center gap-2.5">
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-teal-600 text-white shadow-xs">
                <HeartPulse className="h-5 w-5" aria-hidden="true" />
              </div>
              <div>
                <span className="text-base font-bold tracking-tight text-slate-900">
                  CareBridge
                </span>
                <p className="hidden text-[11px] text-slate-500 sm:block">
                  Care-continuity companion
                </p>
              </div>
            </NavLink>
          </div>

          <div className="flex items-center gap-3">
            {user?.role !== 'patient' && patients.length > 0 && (
              <div className="hidden items-center gap-2 sm:flex">
                <label
                  htmlFor="active-patient-select"
                  className="text-xs font-medium text-slate-500"
                >
                  Active Patient:
                </label>
                <select
                  id="active-patient-select"
                  value={selectedPatientId}
                  onChange={(e) => selectPatient(e.target.value)}
                  className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-800 focus:border-teal-500 focus:outline-none"
                >
                  {patients.map((p) => (
                    <option key={p.patient_id} value={p.patient_id}>
                      {p.full_name} {p.email ? `(${p.email})` : ''}
                    </option>
                  ))}
                </select>
              </div>
            )}

            <span
              className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-medium ${roleBadge.cls}`}
            >
              <RoleIcon className="h-3.5 w-3.5" aria-hidden="true" />
              <span className="hidden sm:inline">{roleBadge.label}</span>
              <span className="sm:hidden capitalize">{user?.role}</span>
            </span>

            <div className="hidden text-right md:block">
              <p className="text-xs font-semibold text-slate-900">
                {user?.full_name || user?.name}
              </p>
              <p className="text-[11px] text-slate-500">{user?.email}</p>
            </div>

            <button
              type="button"
              onClick={handleLogout}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100"
            >
              <LogOut className="h-3.5 w-3.5" aria-hidden="true" />
              <span className="hidden sm:inline">Sign out</span>
            </button>
          </div>
        </div>
      </header>

      <div className="mx-auto flex w-full max-w-7xl flex-1 gap-6 px-4 py-6 sm:px-6">
        <aside
          className={`${
            menuOpen ? 'fixed inset-y-16 left-0 z-20 block w-64 bg-white p-4 shadow-xl' : 'hidden'
          } lg:static lg:block lg:w-60 lg:shrink-0 lg:bg-transparent lg:p-0 lg:shadow-none`}
        >
          <nav aria-label="Main navigation" className="space-y-1">
            {user?.role !== 'patient' && patients.length > 0 && (
              <div className="mb-4 sm:hidden">
                <label
                  htmlFor="mobile-patient-select"
                  className="mb-1 block text-xs font-medium text-slate-500"
                >
                  Active Patient
                </label>
                <select
                  id="mobile-patient-select"
                  value={selectedPatientId}
                  onChange={(e) => selectPatient(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-xs text-slate-800"
                >
                  {patients.map((p) => (
                    <option key={p.patient_id} value={p.patient_id}>
                      {p.full_name}
                    </option>
                  ))}
                </select>
              </div>
            )}

            {navItems.map((item) => {
              const Icon = item.icon
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  onClick={() => setMenuOpen(false)}
                  className={({ isActive }) =>
                    `flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition ${
                      isActive
                        ? 'bg-teal-600 text-white shadow-xs'
                        : 'text-slate-700 hover:bg-slate-200/70'
                    }`
                  }
                >
                  <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                  <span>{item.label}</span>
                </NavLink>
              )
            })}
          </nav>
        </aside>

        <main className="min-w-0 flex-1">
          <Outlet />
        </main>
      </div>

      <footer className="border-t border-slate-200 bg-white py-3 text-center text-xs text-slate-500">
        CareBridge is a care-coordination tool only. It does not provide medical
        diagnosis, triage, treatment advice, or dosage recommendations.
      </footer>
    </div>
  )
}


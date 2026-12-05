import { useEffect, useState } from 'react'
import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import {
  Activity,
  Bell,
  Calendar,
  Camera,
  ClipboardList,
  Cross,
  FileHeart,
  LayoutDashboard,
  LogOut,
  Menu,
  Pill,
  ShieldCheck,
  Stethoscope,
  UserCheck,
  UserCircle,
  Wifi,
  WifiOff,
  X,
} from 'lucide-react'
import api from '../api/client'
import { useAuth } from '../context/AuthContext'
import { useLanguage } from '../context/LanguageContext'
import CareChatbot from './CareChatbot'
import LanguageSwitcher from './LanguageSwitcher'

export default function Layout() {
  const { user, logout, selectedPatientId, selectPatient } = useAuth()
  const { t, setLang } = useLanguage()
  const navigate = useNavigate()
  const [menuOpen, setMenuOpen] = useState(false)
  const [patients, setPatients] = useState([])
  const [activeProfile, setActiveProfile] = useState(null)
  const [online, setOnline] = useState(
    typeof navigator !== 'undefined' ? navigator.onLine : true
  )

  useEffect(() => {
    const onOnline = () => setOnline(true)
    const onOffline = () => setOnline(false)
    window.addEventListener('online', onOnline)
    window.addEventListener('offline', onOffline)
    return () => {
      window.removeEventListener('online', onOnline)
      window.removeEventListener('offline', onOffline)
    }
  }, [])

  useEffect(() => {
    let active = true
    async function loadAccessiblePatients() {
      if (!user || user.role === 'patient') return
      try {
        const endpoint = user.role === 'doctor' ? '/patients/directory' : '/patients'
        const { data } = await api.get(endpoint)
        if (!active) return
        const list = data.patients || []
        setPatients(list)
        const isCurrentValid =
          selectedPatientId && list.some((p) => p.patient_id === selectedPatientId)
        if (!isCurrentValid) {
          selectPatient(list.length > 0 ? list[0].patient_id : '')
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

  useEffect(() => {
    let active = true
    async function loadPatientStrip() {
      const targetId = user?.role === 'patient' ? user?.id : selectedPatientId
      if (!targetId) {
        setActiveProfile(null)
        return
      }
      try {
        const { data } = await api.get(`/patients/${targetId}`)
        if (active) {
          setActiveProfile(data.patient)
          if (
            user?.role === 'patient' &&
            data.patient?.preferred_language &&
            !localStorage.getItem('carebridge_lang')
          ) {
            setLang(data.patient.preferred_language)
          }
        }
      } catch {
        if (active) setActiveProfile(null)
      }
    }
    loadPatientStrip()
    return () => {
      active = false
    }
  }, [user, selectedPatientId, setLang])

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  const navItems = [
    { to: '/dashboard', label: t('navHub'), icon: LayoutDashboard },
    { to: '/profile', label: t('navChart'), icon: UserCircle },
    { to: '/reports', label: t('navReports'), icon: FileHeart },
    { to: '/medications', label: t('navMeds'), icon: Pill },
    { to: '/appointments', label: t('navAppts'), icon: Calendar },
    { to: '/care-plans', label: t('navPlans'), icon: ClipboardList },
    { to: '/notifications', label: t('navAlerts'), icon: Bell },
  ]

  if (user?.role === 'patient') {
    navItems.splice(3, 0, {
      to: '/caregivers',
      label: t('navCaregivers'),
      icon: UserCheck,
    })
  }

  const roleBadge =
    user?.role === 'doctor'
      ? {
          label: 'Attending Doctor • Direct Access',
          cls: 'bg-sky-50 text-sky-900 border-sky-200',
          icon: Stethoscope,
        }
      : user?.role === 'caregiver'
      ? {
          label: 'Caregiver • Approval Required',
          cls: 'bg-amber-50 text-amber-900 border-amber-200',
          icon: ShieldCheck,
        }
      : {
          label: 'Patient Portal',
          cls: 'bg-teal-50 text-teal-900 border-teal-200',
          icon: Activity,
        }

  const RoleIcon = roleBadge.icon

  return (
    <div className="clinical-grid-bg min-h-screen flex flex-col">
      <header className="sticky top-0 z-30 border-b border-slate-200/90 bg-white/95 shadow-2xs backdrop-blur print:hidden">
        <div className="h-1 w-full bg-gradient-to-r from-teal-600 via-cyan-500 to-sky-600" />
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-3 px-4 py-3 sm:px-6">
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
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-teal-600 to-sky-600 text-white shadow-sm">
                <Cross className="h-5 w-5" aria-hidden="true" />
              </div>
              <div>
                <div className="flex items-center gap-1.5">
                  <span className="text-base font-extrabold tracking-tight text-slate-900">
                    CareBridge
                  </span>
                  <span className="hidden rounded-md bg-teal-50 px-1.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-teal-700 sm:inline">
                    {t('brandBadge')}
                  </span>
                </div>
                <p className="hidden text-[11px] text-slate-500 sm:block">
                  {t('brandSub')}
                </p>
              </div>
            </NavLink>
          </div>

          <div className="flex items-center gap-2.5">
            <span
              className={`hidden items-center gap-1 rounded-full border px-2.5 py-1 text-[11px] font-semibold md:inline-flex ${
                online
                  ? 'border-emerald-200 bg-emerald-50 text-emerald-700'
                  : 'border-amber-200 bg-amber-50 text-amber-800'
              }`}
              title="Connectivity status for rural/PHC sync"
            >
              {online ? (
                <Wifi className="h-3 w-3" aria-hidden="true" />
              ) : (
                <WifiOff className="h-3 w-3" aria-hidden="true" />
              )}
              <span>{online ? t('onlineLabel') : t('offlineLabel')}</span>
            </span>

            <LanguageSwitcher />

            {user?.role !== 'patient' && patients.length > 0 && (
              <div className="hidden items-center gap-2 sm:flex">
                <label
                  htmlFor="active-patient-select"
                  className="text-xs font-semibold text-slate-500"
                >
                  {t('chartLabel')}
                </label>
                <select
                  id="active-patient-select"
                  value={selectedPatientId}
                  onChange={(e) => selectPatient(e.target.value)}
                  className="max-w-48 rounded-xl border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-800 focus:border-teal-500 focus:outline-none"
                >
                  {patients.map((p) => (
                    <option key={p.patient_id} value={p.patient_id}>
                      {p.full_name} {p.health_card_id ? `(${p.health_card_id})` : ''}
                    </option>
                  ))}
                </select>
              </div>
            )}

            <span
              className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-semibold ${roleBadge.cls}`}
            >
              <RoleIcon className="h-3.5 w-3.5" aria-hidden="true" />
              <span className="hidden lg:inline">{roleBadge.label}</span>
              <span className="lg:hidden capitalize">{user?.role}</span>
            </span>

            <button
              type="button"
              onClick={handleLogout}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100"
            >
              <LogOut className="h-3.5 w-3.5" aria-hidden="true" />
              <span className="hidden sm:inline">{t('signOut')}</span>
            </button>
          </div>
        </div>

        {activeProfile && (
          <div className="border-t border-slate-100 bg-sky-50/70 px-4 py-1.5 text-xs">
            <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-2 sm:px-2">
              <div className="flex flex-wrap items-center gap-2.5 text-slate-700">
                <span className="font-bold text-slate-900">
                  {activeProfile.full_name}
                </span>
                {activeProfile.health_card_id && (
                  <span className="rounded-md bg-teal-100 px-2 py-0.5 text-[11px] font-bold text-teal-900">
                    ID: {activeProfile.health_card_id}
                  </span>
                )}
                {activeProfile.village_town && (
                  <span className="text-slate-600">
                    {activeProfile.village_town}
                    {activeProfile.district ? `, ${activeProfile.district}` : ''}
                  </span>
                )}
                {activeProfile.phc_name && (
                  <span className="rounded-md bg-sky-100 px-2 py-0.5 text-[11px] font-semibold text-sky-900">
                    PHC: {activeProfile.phc_name}
                  </span>
                )}
                {activeProfile.blood_group && activeProfile.blood_group !== 'unknown' && (
                  <span className="rounded-md bg-rose-100 px-2 py-0.5 text-[11px] font-bold text-rose-800">
                    Blood: {activeProfile.blood_group}
                  </span>
                )}
                {activeProfile.allergies && activeProfile.allergies.length > 0 && (
                  <span className="rounded-md bg-amber-100 px-2 py-0.5 text-[11px] font-bold text-amber-900">
                    Allergies: {activeProfile.allergies.join(', ')}
                  </span>
                )}
              </div>
              <NavLink
                to="/reports"
                className="inline-flex items-center gap-1 font-semibold text-teal-700 hover:underline"
              >
                <Camera className="h-3.5 w-3.5" aria-hidden="true" />
                {t('uploadReportBtn')}
              </NavLink>
            </div>
          </div>
        )}
      </header>

      <div className="mx-auto flex w-full max-w-7xl flex-1 gap-6 px-4 py-6 sm:px-6">
        <aside
          className={`${
            menuOpen ? 'fixed inset-y-16 left-0 z-20 block w-64 bg-white p-4 shadow-xl' : 'hidden'
          } lg:static lg:block lg:w-64 lg:shrink-0 lg:bg-transparent lg:p-0 lg:shadow-none print:hidden`}
        >
          <div className="rounded-2xl border border-slate-200/80 bg-white p-3 shadow-2xs">
            <p className="mb-2 px-3 text-[11px] font-bold uppercase tracking-wider text-slate-400">
              {t('clinicalNav')}
            </p>
            <nav aria-label="Main navigation" className="space-y-1">
              {user?.role !== 'patient' && patients.length > 0 && (
                <div className="mb-4 sm:hidden">
                  <label
                    htmlFor="mobile-patient-select"
                    className="mb-1 block text-xs font-medium text-slate-500"
                  >
                    Active Patient Chart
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
                      `flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-semibold transition ${
                        isActive
                          ? 'bg-gradient-to-r from-teal-600 to-sky-600 text-white shadow-xs'
                          : 'text-slate-700 hover:bg-slate-100'
                      }`
                    }
                  >
                    <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                    <span>{item.label}</span>
                  </NavLink>
                )
              })}
            </nav>

            <div className="mt-4 rounded-xl border border-teal-100 bg-gradient-to-br from-teal-50 to-sky-50 p-3">
              <p className="text-xs font-bold text-teal-900">{t('quickUploadTitle')}</p>
              <p className="mt-0.5 text-[11px] text-teal-800/80">
                {t('quickUploadDesc')}
              </p>
              <NavLink
                to="/reports"
                onClick={() => setMenuOpen(false)}
                className="mt-2.5 inline-flex w-full items-center justify-center gap-1.5 rounded-lg bg-teal-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-teal-700"
              >
                <Camera className="h-3.5 w-3.5" aria-hidden="true" />
                {t('uploadReportBtn')}
              </NavLink>
            </div>
          </div>
        </aside>

        <main className="min-w-0 flex-1 pb-16">
          <Outlet />
        </main>
      </div>

      <footer className="border-t border-slate-200 bg-white py-3 text-center text-xs text-slate-500 print:hidden">
        {t('safetyFooter')}
      </footer>

      <div className="print:hidden">
        <CareChatbot />
      </div>
    </div>
  )
}

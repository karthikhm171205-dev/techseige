import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Activity, Camera, Cross, Lock, Mail, ShieldCheck, Stethoscope } from 'lucide-react'
import { getErrorMessage } from '../api/client'
import { useAuth } from '../context/AuthContext'
import { ErrorBanner } from '../components/StatusFeedback'

export default function LoginPage() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    if (!email.trim() || !password) {
      setError('Please enter both your email and password.')
      return
    }
    try {
      setSubmitting(true)
      await login(email.trim(), password)
      navigate('/dashboard')
    } catch (err) {
      setError(getErrorMessage(err, 'Unable to sign in'))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="clinical-grid-bg flex min-h-screen items-center justify-center px-4 py-10">
      <div className="grid w-full max-w-4xl overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-xl md:grid-cols-2">
        <div className="flex flex-col justify-between bg-gradient-to-br from-teal-700 via-teal-600 to-sky-700 p-8 text-white">
          <div>
            <div className="inline-flex items-center gap-2.5 rounded-2xl bg-white/15 px-3.5 py-2 backdrop-blur-xs">
              <Cross className="h-5 w-5" aria-hidden="true" />
              <span className="text-sm font-bold tracking-wide">CAREBRIDGE HOSPITAL PORTAL</span>
            </div>
            <h1 className="mt-6 text-2xl font-extrabold leading-snug">
              Coordinated hospital care for patients, caregivers &amp; doctors.
            </h1>
            <p className="mt-3 text-sm text-teal-50/90">
              Upload report and medication photos, track schedules, and keep critical clinical
              information directly accessible to doctors.
            </p>
          </div>

          <ul className="mt-8 space-y-3 text-xs text-teal-50">
            <li className="flex items-center gap-2.5">
              <Stethoscope className="h-4 w-4 shrink-0 text-cyan-200" aria-hidden="true" />
              <span>Doctors get direct clinical access to patient charts &amp; reports</span>
            </li>
            <li className="flex items-center gap-2.5">
              <ShieldCheck className="h-4 w-4 shrink-0 text-cyan-200" aria-hidden="true" />
              <span>Caregivers require explicit patient approval &amp; respect report privacy</span>
            </li>
            <li className="flex items-center gap-2.5">
              <Camera className="h-4 w-4 shrink-0 text-cyan-200" aria-hidden="true" />
              <span>Upload photos of lab reports, scans, and pill bottles</span>
            </li>
            <li className="flex items-center gap-2.5">
              <Activity className="h-4 w-4 shrink-0 text-cyan-200" aria-hidden="true" />
              <span>Built-in CareBridge Hospital Assistant &amp; reminder alerts</span>
            </li>
          </ul>
        </div>

        <div className="p-8">
          <h2 className="text-xl font-bold text-slate-900">Sign in to your account</h2>
          <p className="mt-1 text-xs text-slate-500">
            Access your patient chart, caregiver portal, or doctor workspace
          </p>

          <div className="my-4">
            <ErrorBanner message={error} onDismiss={() => setError('')} />
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label
                htmlFor="login-email"
                className="mb-1 block text-xs font-semibold text-slate-700"
              >
                Email address
              </label>
              <div className="relative">
                <Mail
                  className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400"
                  aria-hidden="true"
                />
                <input
                  id="login-email"
                  type="email"
                  autoComplete="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@example.test"
                  className="w-full rounded-xl border border-slate-300 py-2 pl-9 pr-3 text-sm focus:border-teal-500 focus:outline-none"
                />
              </div>
            </div>

            <div>
              <label
                htmlFor="login-password"
                className="mb-1 block text-xs font-semibold text-slate-700"
              >
                Password
              </label>
              <div className="relative">
                <Lock
                  className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400"
                  aria-hidden="true"
                />
                <input
                  id="login-password"
                  type="password"
                  autoComplete="current-password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full rounded-xl border border-slate-300 py-2 pl-9 pr-3 text-sm focus:border-teal-500 focus:outline-none"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full rounded-xl bg-gradient-to-r from-teal-600 to-sky-600 px-4 py-2.5 text-sm font-semibold text-white shadow-xs transition hover:opacity-95 disabled:opacity-60"
            >
              {submitting ? 'Signing in...' : 'Sign in'}
            </button>
          </form>

          <p className="mt-6 text-center text-xs text-slate-600">
            New to CareBridge?{' '}
            <Link to="/register" className="font-semibold text-teal-700 hover:underline">
              Create an account
            </Link>
          </p>
        </div>
      </div>
    </div>
  )
}

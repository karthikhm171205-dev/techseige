import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Cross, ShieldCheck, Stethoscope, User } from 'lucide-react'
import { getErrorMessage } from '../api/client'
import { useAuth } from '../context/AuthContext'
import { ErrorBanner, SuccessBanner } from '../components/StatusFeedback'

const ROLES = [
  {
    value: 'patient',
    title: 'Patient',
    desc: 'Manage your chart, upload report/medication photos, and approve or revoke caregivers.',
    icon: User,
  },
  {
    value: 'caregiver',
    title: 'Caregiver',
    desc: 'Assist approved patients and view shared caregiver-visible reports & schedules.',
    icon: ShieldCheck,
  },
  {
    value: 'doctor',
    title: 'Doctor',
    desc: 'Direct clinical access to patient charts, medical reports, and uploaded scans without prior approval.',
    icon: Stethoscope,
  },
]

export default function RegisterPage() {
  const { register, login } = useAuth()
  const navigate = useNavigate()
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [role, setRole] = useState('patient')
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setSuccess('')
    if (!name.trim() || !email.trim() || password.length < 8) {
      setError('Name, valid email, and a password of at least 8 characters are required.')
      return
    }
    try {
      setSubmitting(true)
      await register({ name: name.trim(), email: email.trim(), password, role })
      setSuccess('Account created! Opening your CareBridge portal...')
      await login(email.trim(), password)
      navigate('/dashboard')
    } catch (err) {
      setError(getErrorMessage(err, 'Registration failed'))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="clinical-grid-bg flex min-h-screen items-center justify-center px-4 py-10">
      <div className="w-full max-w-lg rounded-3xl border border-slate-200 bg-white p-8 shadow-xl">
        <div className="mb-6 flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-teal-600 to-sky-600 text-white">
            <Cross className="h-6 w-6" aria-hidden="true" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-slate-900">Create CareBridge Account</h1>
            <p className="text-xs text-slate-500">
              Select your role in the hospital &amp; home care network
            </p>
          </div>
        </div>

        <div className="mb-4 space-y-2">
          <ErrorBanner message={error} onDismiss={() => setError('')} />
          <SuccessBanner message={success} />
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label htmlFor="reg-name" className="mb-1 block text-xs font-semibold text-slate-700">
              Full name
            </label>
            <input
              id="reg-name"
              type="text"
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Alex Taylor"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-500 focus:outline-none"
            />
          </div>

          <div>
            <label htmlFor="reg-email" className="mb-1 block text-xs font-semibold text-slate-700">
              Email address
            </label>
            <input
              id="reg-email"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="alex@example.test"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-500 focus:outline-none"
            />
          </div>

          <div>
            <label htmlFor="reg-password" className="mb-1 block text-xs font-semibold text-slate-700">
              Password (minimum 8 characters)
            </label>
            <input
              id="reg-password"
              type="password"
              minLength={8}
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-teal-500 focus:outline-none"
            />
          </div>

          <fieldset>
            <legend className="mb-2 text-xs font-semibold text-slate-700">Account role</legend>
            <div className="grid gap-2.5">
              {ROLES.map((item) => {
                const Icon = item.icon
                const active = role === item.value
                return (
                  <label
                    key={item.value}
                    className={`flex cursor-pointer items-start gap-3 rounded-xl border p-3 transition ${
                      active
                        ? 'border-teal-600 bg-teal-50/70 ring-1 ring-teal-600'
                        : 'border-slate-200 hover:bg-slate-50'
                    }`}
                  >
                    <input
                      type="radio"
                      name="role"
                      value={item.value}
                      checked={active}
                      onChange={() => setRole(item.value)}
                      className="mt-1"
                    />
                    <Icon
                      className={`mt-0.5 h-4 w-4 shrink-0 ${
                        active ? 'text-teal-700' : 'text-slate-400'
                      }`}
                      aria-hidden="true"
                    />
                    <div>
                      <p className="text-sm font-semibold text-slate-900">{item.title}</p>
                      <p className="text-xs text-slate-600">{item.desc}</p>
                    </div>
                  </label>
                )
              })}
            </div>
          </fieldset>

          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-xl bg-gradient-to-r from-teal-600 to-sky-600 px-4 py-2.5 text-sm font-semibold text-white shadow-xs transition hover:opacity-95 disabled:opacity-60"
          >
            {submitting ? 'Creating account...' : 'Create account'}
          </button>
        </form>

        <p className="mt-6 text-center text-xs text-slate-600">
          Already have an account?{' '}
          <Link to="/login" className="font-semibold text-teal-700 hover:underline">
            Sign in
          </Link>
        </p>
      </div>
    </div>
  )
}

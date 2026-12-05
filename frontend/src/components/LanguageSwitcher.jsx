import { Globe } from 'lucide-react'
import { useLanguage } from '../context/LanguageContext'

export default function LanguageSwitcher({ className = '' }) {
  const { lang, setLang, languages } = useLanguage()

  return (
    <div
      className={`inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-slate-50 px-2.5 py-1 ${className}`}
    >
      <Globe className="h-3.5 w-3.5 shrink-0 text-teal-700" aria-hidden="true" />
      <select
        value={lang}
        onChange={(e) => setLang(e.target.value)}
        aria-label="Select application language"
        className="bg-transparent text-xs font-semibold text-slate-800 focus:outline-none"
      >
        {languages.map((item) => (
          <option key={item.code} value={item.code}>
            {item.native} ({item.label})
          </option>
        ))}
      </select>
    </div>
  )
}


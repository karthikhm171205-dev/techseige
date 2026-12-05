import { createContext, useCallback, useContext, useState } from 'react'
import { LANGUAGES, TRANSLATIONS } from '../i18n/translations'

const SPEECH_MAP = Object.fromEntries(LANGUAGES.map((l) => [l.code, l.speech]))

const LanguageContext = createContext(null)

export function LanguageProvider({ children }) {
  const [lang, setLangState] = useState(
    () => localStorage.getItem('carebridge_lang') || 'en'
  )

  const setLang = useCallback((next) => {
    const valid = TRANSLATIONS[next] ? next : 'en'
    setLangState(valid)
    localStorage.setItem('carebridge_lang', valid)
  }, [])

  const t = useCallback(
    (key) => TRANSLATIONS[lang]?.[key] || TRANSLATIONS.en[key] || key,
    [lang]
  )

  const speak = useCallback(
    (text) => {
      if (typeof window === 'undefined' || !('speechSynthesis' in window) || !text) {
        return false
      }
      window.speechSynthesis.cancel()
      const utterance = new SpeechSynthesisUtterance(text)
      utterance.lang = SPEECH_MAP[lang] || 'en-IN'
      utterance.rate = 0.95
      window.speechSynthesis.speak(utterance)
      return true
    },
    [lang]
  )

  return (
    <LanguageContext.Provider value={{ lang, setLang, t, speak, languages: LANGUAGES }}>
      {children}
    </LanguageContext.Provider>
  )
}

export function useLanguage() {
  const ctx = useContext(LanguageContext)
  if (!ctx) {
    throw new Error('useLanguage must be used inside LanguageProvider')
  }
  return ctx
}

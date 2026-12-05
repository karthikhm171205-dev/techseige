import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  ArrowRight,
  Bot,
  MessageSquareHeart,
  Send,
  ShieldAlert,
  Sparkles,
  Volume2,
  X,
} from 'lucide-react'
import api, { getErrorMessage } from '../api/client'
import { useAuth } from '../context/AuthContext'
import { useLanguage } from '../context/LanguageContext'

const DEFAULT_SUGGESTIONS = [
  'Show my active medications',
  'Show my rural health card and offline support',
  'How do I upload a report photo?',
  'How does doctor access work?',
]

export default function CareChatbot() {
  const { user, selectedPatientId } = useAuth()
  const { lang, speak, t } = useLanguage()
  const navigate = useNavigate()
  const [open, setOpen] = useState(false)
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)
  const [messages, setMessages] = useState([])

  if (!user) return null

  const allMessages = [
    {
      id: 'welcome',
      sender: 'bot',
      text: t('botWelcome'),
      actions: [
        { label: t('uploadReportBtn'), path: '/reports' },
        { label: t('navMeds'), path: '/medications' },
      ],
      suggestions: DEFAULT_SUGGESTIONS,
    },
    ...messages,
  ]

  const sendMessage = async (textToSend) => {
    const trimmed = (textToSend ?? input).trim()
    if (!trimmed || sending) return

    const userMsg = {
      id: `u-${Date.now()}`,
      sender: 'user',
      text: trimmed,
    }
    setMessages((prev) => [...prev, userMsg])
    if (textToSend === undefined) setInput('')
    setSending(true)

    try {
      const payload = { message: trimmed, language: lang }
      if (user.role !== 'patient' && selectedPatientId) {
        payload.patient_id = selectedPatientId
      }
      const { data } = await api.post('/assistant/chat', payload)
      setMessages((prev) => [
        ...prev,
        {
          id: `b-${Date.now()}`,
          sender: 'bot',
          text: data.reply,
          actions: data.actions || [],
          suggestions: data.suggestions || [],
          safetyNote: data.safety_note,
        },
      ])
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          id: `err-${Date.now()}`,
          sender: 'bot',
          text: getErrorMessage(err, 'Unable to reach CareBridge Assistant right now.'),
        },
      ])
    } finally {
      setSending(false)
    }
  }

  return (
    <div className="fixed bottom-5 right-5 z-40 flex flex-col items-end gap-3">
      {open && (
        <section
          aria-label={t('botTitle')}
          className="flex h-[500px] w-[360px] max-w-[calc(100vw-2rem)] flex-col overflow-hidden rounded-2xl border border-teal-200 bg-white shadow-2xl"
        >
          <div className="flex items-center justify-between bg-gradient-to-r from-teal-700 to-sky-700 px-4 py-3 text-white">
            <div className="flex items-center gap-2.5">
              <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-white/20">
                <Bot className="h-4 w-4" aria-hidden="true" />
              </div>
              <div>
                <h2 className="text-sm font-bold leading-tight">{t('botTitle')}</h2>
                <p className="text-[11px] text-teal-100">{t('botSub')}</p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setOpen(false)}
              className="rounded-lg p-1 text-white/80 hover:bg-white/15 hover:text-white"
              aria-label="Close CareBridge Assistant"
            >
              <X className="h-4 w-4" />
            </button>
          </div>

          <div className="flex items-center gap-1.5 border-b border-amber-100 bg-amber-50 px-3 py-1.5 text-[11px] text-amber-900">
            <ShieldAlert className="h-3.5 w-3.5 shrink-0 text-amber-700" aria-hidden="true" />
            <span>{t('botSafetyStrip')}</span>
          </div>

          <div className="flex-1 space-y-3 overflow-y-auto bg-slate-50 p-3.5">
            {allMessages.map((msg) => (
              <div
                key={msg.id}
                className={`flex flex-col ${
                  msg.sender === 'user' ? 'items-end' : 'items-start'
                }`}
              >
                <div
                  className={`max-w-[88%] rounded-2xl px-3.5 py-2.5 text-xs leading-relaxed shadow-2xs ${
                    msg.sender === 'user'
                      ? 'bg-teal-600 text-white'
                      : 'border border-slate-200 bg-white text-slate-800'
                  }`}
                >
                  <p>{msg.text}</p>

                  {msg.sender === 'bot' && (
                    <button
                      type="button"
                      onClick={() => speak(msg.text)}
                      className="mt-2 inline-flex items-center gap-1 rounded-md border border-slate-200 bg-slate-50 px-2 py-0.5 text-[10px] font-semibold text-slate-600 hover:bg-slate-100"
                    >
                      <Volume2 className="h-3 w-3" aria-hidden="true" />
                      {t('listen')}
                    </button>
                  )}

                  {msg.actions && msg.actions.length > 0 && (
                    <div className="mt-2.5 flex flex-wrap gap-1.5">
                      {msg.actions.map((act) => (
                        <button
                          key={`${msg.id}-${act.path}-${act.label}`}
                          type="button"
                          onClick={() => {
                            navigate(act.path)
                            setOpen(false)
                          }}
                          className="inline-flex items-center gap-1 rounded-lg bg-teal-50 px-2.5 py-1 text-[11px] font-semibold text-teal-800 hover:bg-teal-100"
                        >
                          <span>{act.label}</span>
                          <ArrowRight className="h-3 w-3" aria-hidden="true" />
                        </button>
                      ))}
                    </div>
                  )}
                </div>

                {msg.suggestions && msg.suggestions.length > 0 && (
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {msg.suggestions.map((sug) => (
                      <button
                        key={`${msg.id}-${sug}`}
                        type="button"
                        onClick={() => sendMessage(sug)}
                        className="inline-flex items-center gap-1 rounded-full border border-sky-200 bg-sky-50 px-2.5 py-1 text-[11px] font-medium text-sky-800 hover:bg-sky-100"
                      >
                        <Sparkles className="h-2.5 w-2.5" aria-hidden="true" />
                        <span>{sug}</span>
                      </button>
                    ))}
                  </div>
                )}
              </div>
            ))}
            {sending && (
              <div className="text-xs italic text-slate-500">
                CareBridge Assistant...
              </div>
            )}
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault()
              sendMessage()
            }}
            className="flex items-center gap-2 border-t border-slate-200 bg-white p-2.5"
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={t('botInputPlaceholder')}
              aria-label="Ask CareBridge Assistant"
              className="flex-1 rounded-xl border border-slate-300 px-3 py-2 text-xs focus:border-teal-500 focus:outline-none"
            />
            <button
              type="submit"
              disabled={sending || !input.trim()}
              className="flex h-8 w-8 items-center justify-center rounded-xl bg-teal-600 text-white hover:bg-teal-700 disabled:opacity-50"
              aria-label="Send message"
            >
              <Send className="h-3.5 w-3.5" />
            </button>
          </form>
        </section>
      )}

      <button
        type="button"
        onClick={() => setOpen((prev) => !prev)}
        className="inline-flex items-center gap-2 rounded-full bg-gradient-to-r from-teal-600 to-sky-600 px-4 py-3 text-xs font-bold text-white shadow-lg transition hover:scale-105 hover:shadow-xl"
        aria-expanded={open}
        aria-label="Toggle CareBridge Hospital Assistant"
      >
        <MessageSquareHeart className="h-4 w-4" aria-hidden="true" />
        <span>{open ? t('botHideButton') : t('botButton')}</span>
      </button>
    </div>
  )
}

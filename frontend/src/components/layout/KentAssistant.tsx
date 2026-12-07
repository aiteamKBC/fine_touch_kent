import {
  ImagePlus,
  LoaderCircle,
  MessageCircle,
  Mic,
  MicOff,
  Play,
  Send,
  Square,
  User,
  X,
} from 'lucide-react'
import { useEffect, useMemo, useRef, useState, type ClipboardEvent, type ReactNode } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { ApiError, apiPost, errorDetail } from '@/lib/api'
import { useSettings } from '@/lib/queries'
import { lp, useLang } from '@/lib/useLang'
import { whatsappLink } from '@/lib/whatsapp'
import { useAssistant, type ChatMessage } from '@/stores/assistant'
import '@/styles/assistant.css'

const MAX_IMAGE_BYTES = 8 * 1024 * 1024

// Minimal Web Speech API typing (not in TypeScript's DOM lib).
type Recognition = {
  lang: string
  interimResults: boolean
  onresult: ((e: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null
  onend: (() => void) | null
  onerror: (() => void) | null
  start: () => void
  stop: () => void
}
type RecognitionCtor = new () => Recognition
const SpeechRecognitionImpl: RecognitionCtor | undefined =
  typeof window === 'undefined'
    ? undefined
    : ((window as unknown as Record<string, RecognitionCtor | undefined>).SpeechRecognition ??
      (window as unknown as Record<string, RecognitionCtor | undefined>).webkitSpeechRecognition)
const canSpeak = typeof window !== 'undefined' && 'speechSynthesis' in window

/** Site links in a reply: “[الأطقم](/ar/sets)”, or a bare “/ar/sets” as a fallback. */
const SITE_LINK = /\[([^\]\n]{1,80})\]\((\/(?:ar|en)(?:\/[a-z0-9-]+)*\/?)\)|(\/(?:ar|en)(?:\/[a-z0-9-]+)*\/?)/g

/** The reply as it is read aloud: link labels only, never the paths. */
function spokenReply(text: string): string {
  return text.replace(SITE_LINK, (_m, label: string | undefined) => label ?? '')
}

/**
 * A reply, with its site links as in-site links. Only the label is shown, so an Arabic
 * reply never shows a Latin path; a bare path shows a label in the page language.
 */
function ReplyText({
  text,
  onNavigate,
  fallbackLabel,
}: {
  text: string
  onNavigate: () => void
  fallbackLabel: string
}) {
  const nodes: ReactNode[] = []
  let last = 0
  for (const match of text.matchAll(SITE_LINK)) {
    const at = match.index ?? 0
    if (at > last) nodes.push(text.slice(last, at))
    const to = match[2] ?? match[3]
    nodes.push(
      <Link key={at} to={to} onClick={onNavigate}>
        {match[1] ?? fallbackLabel}
      </Link>,
    )
    last = at + match[0].length
  }
  if (last < text.length) nodes.push(text.slice(last))
  return <p dir="auto">{nodes}</p>
}

/**
 * “اسأل كنت”: the floating chat on every page. Its colours are the reverse of the site
 * theme: brown in light mode and cream in dark mode (styles/assistant.css).
 */
export function KentAssistant() {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const { pathname } = useLocation()
  const { data: settings } = useSettings()
  const { open, messages, setOpen, add } = useAssistant()

  const [text, setText] = useState('')
  const [file, setFile] = useState<File | null>(null)
  const [sending, setSending] = useState(false)
  const [listening, setListening] = useState(false)
  const [speakingId, setSpeakingId] = useState<string | null>(null)

  const inputRef = useRef<HTMLTextAreaElement>(null)
  const fileRef = useRef<HTMLInputElement>(null)
  const listRef = useRef<HTMLDivElement>(null)
  const launcherRef = useRef<HTMLButtonElement>(null)
  const recognition = useRef<Recognition | null>(null)

  // Preview of the picture waiting to be sent.
  const preview = useMemo(() => (file ? URL.createObjectURL(file) : null), [file])
  useEffect(() => () => void (preview && URL.revokeObjectURL(preview)), [preview])

  useEffect(() => {
    if (open) inputRef.current?.focus()
  }, [open])

  /** Close the panel and stop any voice input or read-aloud. */
  const close = (refocus = false) => {
    setOpen(false)
    recognition.current?.stop()
    if (canSpeak) window.speechSynthesis.cancel()
    setSpeakingId(null)
    if (refocus) launcherRef.current?.focus()
  }

  useEffect(() => {
    listRef.current?.scrollTo({ top: listRef.current.scrollHeight, behavior: 'smooth' })
  }, [messages.length, sending, open])

  useEffect(() => {
    if (!open) return
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') close(true)
    }
    document.addEventListener('keydown', onKey)
    return () => document.removeEventListener('keydown', onKey)
  })

  const notice = (msg: string) => add({ role: 'assistant', text: msg, notice: true })

  const pickFile = (picked: File | null | undefined) => {
    if (!picked) return
    if (!picked.type.startsWith('image/') || picked.size > MAX_IMAGE_BYTES) {
      notice(
        tr(
          'أرفقوا صورة (JPG أو PNG أو WEBP) بحجم أقل من 8 ميجابايت.',
          'Attach a picture (JPG, PNG or WEBP) under 8 MB.',
        ),
      )
      return
    }
    setFile(picked)
  }

  const onPaste = (e: ClipboardEvent<HTMLTextAreaElement>) => {
    const pasted = Array.from(e.clipboardData.files).find((f) => f.type.startsWith('image/'))
    if (pasted) {
      e.preventDefault()
      pickFile(pasted)
    }
  }

  const send = async () => {
    const question = text.trim()
    if (sending || (!question && !file)) return
    const history = useAssistant
      .getState()
      .messages.filter((m) => !m.notice)
      .map((m) => ({ role: m.role, text: m.text, image: !!m.image }))
    add({
      role: 'user',
      text: question,
      image: !!file,
      imageUrl: file ? URL.createObjectURL(file) : undefined,
    })
    const body = new FormData()
    body.append('messages', JSON.stringify([...history, { role: 'user', text: question }]))
    body.append('page', pathname)
    if (file) body.append('image', file)
    setText('')
    setFile(null)
    setSending(true)
    try {
      const res = await apiPost<{ reply: string }>('assistant/', body, lang)
      add({ role: 'assistant', text: res.reply })
    } catch (error) {
      const unavailable = error instanceof ApiError && error.status === 503
      notice(
        (!unavailable && errorDetail(error)) ||
          (unavailable
            ? tr(
                'المساعد غير متاح حالياً. يمكنكم التواصل مع فريق كنت مباشرة من الزر بالأسفل.',
                'The assistant is unavailable right now. You can reach the Kent team with the button below.',
              )
            : tr(
                'تعذّر إرسال الرسالة. تحققوا من الاتصال وحاولوا مرة أخرى.',
                'The message could not be sent. Check your connection and try again.',
              )),
      )
    } finally {
      setSending(false)
      inputRef.current?.focus()
    }
  }

  const toggleListening = () => {
    if (!SpeechRecognitionImpl) return
    if (listening) return recognition.current?.stop()
    const rec = new SpeechRecognitionImpl()
    rec.lang = lang === 'ar' ? 'ar-EG' : 'en-US'
    rec.interimResults = false
    rec.onresult = (e) => {
      const said = Array.from(e.results)
        .map((r) => r[0]?.transcript ?? '')
        .join(' ')
        .trim()
      if (said) setText((t) => (t ? `${t} ${said}` : said))
    }
    rec.onend = () => setListening(false)
    rec.onerror = () => setListening(false)
    recognition.current = rec
    setListening(true)
    rec.start()
  }

  const toggleSpeak = (m: ChatMessage) => {
    if (!canSpeak) return
    window.speechSynthesis.cancel()
    if (speakingId === m.id) return setSpeakingId(null)
    const utterance = new SpeechSynthesisUtterance(spokenReply(m.text))
    utterance.lang = /[؀-ۿ]/.test(m.text) ? 'ar-EG' : 'en-US'
    utterance.onend = () => setSpeakingId(null)
    utterance.onerror = () => setSpeakingId(null)
    setSpeakingId(m.id)
    window.speechSynthesis.speak(utterance)
  }

  // On a phone the panel covers the page: close it when a link in a reply is followed.
  const onNavigate = () => {
    if (window.matchMedia('(max-width: 640px)').matches) close()
  }

  const teamHref =
    whatsappLink(
      settings?.site.whatsapp,
      tr('مرحباً، أودّ التحدث مع فريق كنت.', 'Hello, I would like to talk to the Kent team.'),
    ) ?? null

  return (
    <>
      {open && (
        <section
          className="ka-panel"
          role="dialog"
          aria-modal="false"
          aria-labelledby="ka-title"
          dir={lang === 'ar' ? 'rtl' : 'ltr'}
        >
          <header className="ka-head">
            <MessageCircle
              className="ka-head-icon"
              size={30}
              strokeWidth={1.4}
              aria-hidden="true"
            />
            <div>
              <h2 id="ka-title">{tr('مساعد كنت', 'Kent assistant')}</h2>
              <p>{tr('مساعد آلي', 'Automated assistant')}</p>
            </div>
            <button
              type="button"
              className="ka-close"
              onClick={() => close(true)}
              aria-label={tr('إغلاق المحادثة', 'Close chat')}
            >
              <X size={24} strokeWidth={1.5} aria-hidden="true" />
            </button>
          </header>

          <div className="ka-log" ref={listRef} aria-live="polite">
            <p className="ka-msg ka-bot">
              {tr(
                'أهلاً بك في كنت. اكتب سؤالك أو أرفق صورة.',
                'Welcome to Kent. Type your question or attach a picture.',
              )}
            </p>
            {messages.map((m) =>
              m.role === 'user' ? (
                <div key={m.id} className="ka-msg ka-user">
                  {m.imageUrl ? (
                    <img src={m.imageUrl} alt={tr('الصورة المرفقة', 'Attached picture')} />
                  ) : (
                    m.image && (
                      <span className="ka-image-note">{tr('صورة مرفقة', 'Picture attached')}</span>
                    )
                  )}
                  {m.text && <p dir="auto">{m.text}</p>}
                </div>
              ) : (
                <div key={m.id} className={`ka-msg ka-bot${m.notice ? 'is-notice' : ''}`}>
                  <ReplyText
                    text={m.text}
                    onNavigate={onNavigate}
                    fallbackLabel={tr('افتح الصفحة', 'Open page')}
                  />
                  {canSpeak && !m.notice && (
                    <button
                      type="button"
                      className="ka-listen"
                      onClick={() => toggleSpeak(m)}
                      aria-pressed={speakingId === m.id}
                    >
                      {speakingId === m.id ? tr('إيقاف', 'Stop') : tr('استمع للرد', 'Listen')}
                      {speakingId === m.id ? (
                        <Square size={14} aria-hidden="true" />
                      ) : (
                        <Play size={15} aria-hidden="true" />
                      )}
                    </button>
                  )}
                </div>
              ),
            )}
            {sending && (
              <p className="ka-msg ka-bot ka-typing">
                <LoaderCircle size={16} className="ka-spin" aria-hidden="true" />
                {tr('يكتب كنت…', 'Kent is typing…')}
              </p>
            )}
          </div>

          <form
            className="ka-compose"
            onSubmit={(e) => {
              e.preventDefault()
              void send()
            }}
          >
            {preview && (
              <div className="ka-attachment">
                <img src={preview} alt="" />
                <span>{file?.name}</span>
                <button
                  type="button"
                  onClick={() => setFile(null)}
                  aria-label={tr('إزالة الصورة', 'Remove picture')}
                >
                  <X size={16} aria-hidden="true" />
                </button>
              </div>
            )}
            <label className="sr-only" htmlFor="ka-input">
              {tr('اكتب استفسارك', 'Type your question')}
            </label>
            <textarea
              id="ka-input"
              ref={inputRef}
              className="ka-input"
              rows={2}
              maxLength={2000}
              value={text}
              placeholder={tr('اكتب استفسارك...', 'Type your question...')}
              onChange={(e) => setText(e.target.value)}
              onPaste={onPaste}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
                  e.preventDefault()
                  void send()
                }
              }}
            />
            <input
              ref={fileRef}
              type="file"
              accept="image/jpeg,image/png,image/webp,image/gif"
              hidden
              onChange={(e) => {
                pickFile(e.target.files?.[0])
                e.target.value = ''
              }}
            />
            <div className="ka-actions">
              <button type="button" className="ka-btn" onClick={() => fileRef.current?.click()}>
                <ImagePlus size={19} strokeWidth={1.5} aria-hidden="true" />
                {tr('أرفق صورة', 'Attach picture')}
              </button>
              {SpeechRecognitionImpl && (
                <button
                  type="button"
                  className="ka-btn"
                  onClick={toggleListening}
                  aria-pressed={listening}
                >
                  {listening ? (
                    <MicOff size={19} strokeWidth={1.5} aria-hidden="true" />
                  ) : (
                    <Mic size={19} strokeWidth={1.5} aria-hidden="true" />
                  )}
                  {listening ? tr('إيقاف', 'Stop') : tr('تحدث', 'Speak')}
                </button>
              )}
              <button
                type="submit"
                className="ka-btn ka-send"
                disabled={sending || (!text.trim() && !file)}
              >
                <Send size={18} strokeWidth={1.5} aria-hidden="true" />
                {tr('إرسال', 'Send')}
              </button>
            </div>
          </form>

          <footer className="ka-foot">
            {teamHref ? (
              <a href={teamHref} target="_blank" rel="noopener noreferrer">
                <User size={19} strokeWidth={1.4} aria-hidden="true" />
                {tr('تواصل مع فريق كنت', 'Contact the Kent team')}
              </a>
            ) : (
              <Link to={lp(lang, '/contact')} onClick={onNavigate}>
                <User size={19} strokeWidth={1.4} aria-hidden="true" />
                {tr('تواصل مع فريق كنت', 'Contact the Kent team')}
              </Link>
            )}
          </footer>
        </section>
      )}

      <button
        ref={launcherRef}
        type="button"
        className="ka-launcher"
        aria-expanded={open}
        onClick={() => (open ? close() : setOpen(true))}
      >
        <span className="ka-launcher-label">{tr('اسأل كنت', 'Ask Kent')}</span>
        <MessageCircle size={24} strokeWidth={1.4} aria-hidden="true" />
      </button>
    </>
  )
}

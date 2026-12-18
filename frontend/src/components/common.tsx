import { useEffect, useRef, type ReactNode } from 'react'
import { createPortal } from 'react-dom'
import { motion, useIsPresent, useReducedMotion } from 'framer-motion'
import { ArrowLeft, X } from 'lucide-react'
import { useApp } from '../context/app'
import { cinematicEase, motionTiming } from './cinema/motion'

export function Failure({ message, retry }: { message: string; retry?: () => void }) {
  const { t } = useApp()
  return <div className="message error" role="alert"><p>{message}</p>{retry && <button className="button secondary small" onClick={retry}>{t('map.retry')}</button>}</div>
}

export function Loading({ label }: { label?: string }) {
  const { t } = useApp()
  return <p className="loading" role="status"><span />{label ?? t('ui.loading')}</p>
}

export function DetailDrawer({ title, onClose, children }: { title: string; onClose: () => void; children: ReactNode }) {
  const { t } = useApp()
  const ref = useRef<HTMLDivElement>(null)
  const closeRef = useRef(onClose)
  closeRef.current = onClose
  const present = useIsPresent()
  const reduced = useReducedMotion()
  useEffect(() => {
    const previouslyFocused = document.activeElement
    const app = document.getElementById('root')!
    const wasInert = app.inert
    const previousOverflow = document.body.style.overflow
    const previousPadding = document.body.style.paddingRight
    const scrollbar = window.innerWidth - document.documentElement.clientWidth
    if (scrollbar) document.body.style.paddingRight = `${scrollbar}px`
    document.body.style.overflow = 'hidden'
    app.inert = true
    ref.current?.querySelector<HTMLButtonElement>('button')?.focus({ preventScroll: true })
    const keyboard = (event: KeyboardEvent) => {
      if (event.key === 'Escape') { event.preventDefault(); closeRef.current(); return }
      if (event.key !== 'Tab') return
      const items = Array.from(ref.current?.querySelectorAll<HTMLElement>('a[href], button:not(:disabled), input:not(:disabled), select:not(:disabled), textarea:not(:disabled), [tabindex="0"]') ?? []).filter((element) => element.getClientRects().length)
      const first = items[0], last = items.at(-1)
      if (!first) { event.preventDefault(); return }
      if (event.shiftKey && (document.activeElement === first || !ref.current?.contains(document.activeElement))) { event.preventDefault(); last?.focus() }
      else if (!event.shiftKey && (document.activeElement === last || !ref.current?.contains(document.activeElement))) { event.preventDefault(); first.focus() }
    }
    document.addEventListener('keydown', keyboard)
    return () => {
      document.removeEventListener('keydown', keyboard)
      app.inert = wasInert
      document.body.style.overflow = previousOverflow
      document.body.style.paddingRight = previousPadding
      if (previouslyFocused instanceof HTMLElement && previouslyFocused.isConnected) previouslyFocused.focus({ preventScroll: true })
    }
  }, [])
  return createPortal(<motion.div className="detail-overlay" initial={{ backgroundColor: '#1c1c1900' }} animate={{ backgroundColor: '#1c1c19aa' }} exit={{ backgroundColor: '#1c1c1900' }}
    transition={{ duration: reduced ? 0 : motionTiming.image }} onClick={(event) => { if (present && event.target === event.currentTarget) onClose() }}>
    <motion.div ref={ref} role="dialog" aria-modal="true" aria-label={title} className="modal detail-drawer" layoutRoot layoutScroll
      initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: reduced ? 0 : motionTiming.image, ease: cinematicEase }}>
    <div className="modal-body">
      <div className="detail-back-row"><button className="text-link" onClick={onClose}><ArrowLeft size={17} />{t('cinema.back')}</button>
        <button className="icon-button" aria-label={t('ui.close')} onClick={onClose}><X size={20} /></button></div>
      <motion.div className="modal-top" initial={reduced ? false : { opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: motionTiming.text, delay: 0.12, ease: cinematicEase }}><h2>{title}</h2></motion.div>
      {children}
    </div>
    </motion.div>
  </motion.div>, document.body)
}

import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from 'react'
import { createPortal, flushSync } from 'react-dom'
import { LayoutGroup, motion, useReducedMotion } from 'framer-motion'
import { districtPhoto } from '../../services/districtPhotos'
import { cinematicEase, motionTiming } from './motion'

type Enter = (slug: string, navigate: () => void, source?: Element | null) => void
const TransitionContext = createContext<Enter>((_slug, navigate) => navigate())
export const useDistrictTransition = () => useContext(TransitionContext)

// A map polygon or text result has no image element. Briefly mount the selected
// district's own photograph at that origin, then hand its layoutId to the hero.
export function DistrictTransition({ children }: { children: ReactNode }) {
  const reduced = useReducedMotion()
  const frame = useRef(0)
  const [origin, setOrigin] = useState<{ slug: string; src: string; box: DOMRect }>()
  useEffect(() => () => cancelAnimationFrame(frame.current), [])
  const enter = useCallback<Enter>((slug, navigate, source) => {
    cancelAnimationFrame(frame.current)
    const photo = districtPhoto({ slug })
    const box = source?.getBoundingClientRect()
    const commit = () => {
      window.scrollTo({ top: 0, behavior: 'instant' })
      flushSync(() => { setOrigin(undefined); navigate() })
      requestAnimationFrame(() => document.getElementById('district-title')?.focus({ preventScroll: true }))
    }
    if (reduced || !photo || !box || box.width < 1 || box.height < 1) { commit(); return }
    flushSync(() => setOrigin({ slug, src: photo.url, box }))
    frame.current = requestAnimationFrame(commit)
  }, [reduced])
  return <TransitionContext.Provider value={enter}><LayoutGroup id="exploration">
    {children}
    {origin && createPortal(<motion.div className="district-origin" layoutId={`district-photo-${origin.slug}`} initial={false}
      transition={{ duration: motionTiming.district, ease: cinematicEase }}
      style={{ position: 'fixed', top: origin.box.top, left: origin.box.left, width: origin.box.width, height: origin.box.height, borderRadius: 24 }}>
      <img src={origin.src} alt="" />
    </motion.div>, document.body)}
  </LayoutGroup></TransitionContext.Provider>
}

import { motion, useReducedMotion } from 'framer-motion'
import type { ReactNode } from 'react'
import { cinematicEase, motionTiming } from './motion'

export function ScrollReveal({ children, className, delay = 0 }: { children: ReactNode; className?: string; delay?: number }) {
  const reduced = useReducedMotion()
  return <motion.div className={className} initial={reduced ? false : { opacity: 0, y: 20 }}
    whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true, amount: 0.12 }}
    transition={{ duration: reduced ? 0 : motionTiming.text, delay: reduced ? 0 : delay, ease: cinematicEase }}>{children}</motion.div>
}

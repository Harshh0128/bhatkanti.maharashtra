import { useCallback, useEffect, useLayoutEffect, useRef, useState, type PointerEvent } from 'react'
import { animate, motion, useReducedMotion, type AnimationPlaybackControls } from 'framer-motion'
import { ArrowLeft, ArrowRight, MoveHorizontal } from 'lucide-react'
import { useApp } from '../../context/app'
import { destinationPhoto } from '../../services/photos'
import type { DestinationCard } from '../../types'
import { CategoryIcon, Photo } from '../PlaceCard'
import { DestinationThumbnailGallery } from './DestinationThumbnailGallery'
import { ScrollReveal } from './ScrollReveal'
import { cinematicEase, motionTiming } from './motion'

export function DestinationCarousel({ district, places, selected, onSelect, onOpen }: {
  district: string; places: DestinationCard[]; selected?: string | null; onSelect: (slug: string) => void; onOpen: (slug: string) => void;
}) {
  const { t, name, language } = useApp()
  const reduced = useReducedMotion()
  const track = useRef<HTMLDivElement>(null)
  const animation = useRef<AnimationPlaybackControls>()
  const scrolling = useRef(false)
  const settleTimer = useRef(0)
  const dragging = useRef<{ pointer: number; x: number; scroll: number }>()
  const dragged = useRef(false)
  const current = useRef(Math.max(0, places.findIndex((place) => place.slug === selected)))
  const [active, setActive] = useState(current.current)
  const [direction, setDirection] = useState(1)
  const changeRef = useRef(onSelect)
  changeRef.current = onSelect

  const goTo = useCallback((requested: number, instant = false, notify = true) => {
    const rail = track.current
    if (!rail || !places.length) return
    const next = Math.max(0, Math.min(places.length - 1, requested))
    const item = rail.children[next] as HTMLElement
    const left = item.offsetLeft - (rail.clientWidth - item.offsetWidth) / 2
    animation.current?.stop()
    clearTimeout(settleTimer.current)
    setDirection(next >= current.current ? 1 : -1)
    current.current = next
    setActive(next)
    if (notify) changeRef.current(places[next].slug)
    scrolling.current = true
    rail.style.scrollSnapType = 'none'
    const finish = () => {
      rail.style.removeProperty('scroll-snap-type')
      scrolling.current = false
    }
    if (reduced || instant) { rail.scrollLeft = left; finish(); return }
    animation.current = animate(rail.scrollLeft, left, {
      duration: motionTiming.slide, ease: cinematicEase,
      onUpdate: (value) => { rail.scrollLeft = value }, onComplete: finish,
    })
  }, [places, reduced])

  useLayoutEffect(() => {
    const rail = track.current
    if (!rail) return
    const observer = new ResizeObserver(() => goTo(current.current, true, false))
    observer.observe(rail)
    return () => { observer.disconnect(); animation.current?.stop(); clearTimeout(settleTimer.current) }
  }, [goTo])

  useEffect(() => {
    const index = places.findIndex((place) => place.slug === selected)
    if (index >= 0 && index !== current.current) goTo(index, true, false)
    else if (current.current >= places.length) goTo(0, true, false)
  }, [selected, places, goTo])

  function nearest() {
    const rail = track.current!
    const center = rail.scrollLeft + rail.clientWidth / 2
    return Array.from(rail.children).reduce((best, element, index) => {
      const item = element as HTMLElement
      const prior = rail.children[best] as HTMLElement
      return Math.abs(item.offsetLeft + item.offsetWidth / 2 - center) < Math.abs(prior.offsetLeft + prior.offsetWidth / 2 - center) ? index : best
    }, 0)
  }
  function scroll() {
    if (scrolling.current || dragging.current) return
    clearTimeout(settleTimer.current)
    settleTimer.current = window.setTimeout(() => goTo(nearest(), true), 130)
  }
  function pointerDown(event: PointerEvent<HTMLDivElement>) {
    animation.current?.stop()
    scrolling.current = false
    dragged.current = false
    if (event.pointerType !== 'mouse' || event.button !== 0) return
    dragging.current = { pointer: event.pointerId, x: event.clientX, scroll: event.currentTarget.scrollLeft }
  }
  function pointerMove(event: PointerEvent<HTMLDivElement>) {
    const start = dragging.current
    if (!start) return
    const distance = event.clientX - start.x
    if (Math.abs(distance) > 5) {
      dragged.current = true
      event.currentTarget.setPointerCapture(event.pointerId)
      event.currentTarget.style.scrollSnapType = 'none'
      event.currentTarget.scrollLeft = start.scroll - distance
    }
  }
  function pointerEnd(event: PointerEvent<HTMLDivElement>) {
    if (!dragging.current) return
    if (event.currentTarget.hasPointerCapture(event.pointerId)) event.currentTarget.releasePointerCapture(event.pointerId)
    dragging.current = undefined
    if (dragged.current) goTo(nearest())
  }

  if (!places.length) return null
  return <section className="cinema-collection editorial-section" id="district-destinations" aria-label={t('cinema.carousel')} aria-roledescription="carousel">
    <ScrollReveal><div className="section-heading"><div><span className="eyebrow">{t('cinema.explore')}</span><h2>{t('cinema.collection')}</h2><p>{t('cinema.collectionIntro')}</p></div>
      <span className="drag-hint"><MoveHorizontal size={18} />{t('cinema.drag')}</span></div></ScrollReveal>
    <motion.div className="cinema-track custom-scrollbar" ref={track} tabIndex={0} aria-label={t('cinema.carousel')}
      initial={reduced ? false : { opacity: 0, x: 32 }} whileInView={{ opacity: 1, x: 0 }} viewport={{ once: true, amount: 0.1 }}
      transition={{ duration: motionTiming.slide, ease: cinematicEase }} onScroll={scroll}
      onPointerDown={pointerDown} onPointerMove={pointerMove} onPointerUp={pointerEnd} onPointerCancel={pointerEnd}
      onClickCapture={(event) => { if (dragged.current) { event.preventDefault(); event.stopPropagation(); dragged.current = false } }}
      onDragStart={(event) => event.preventDefault()} onKeyDown={(event) => {
        if (event.key === 'ArrowRight' || event.key === 'ArrowLeft' || event.key === 'Home' || event.key === 'End') {
          event.preventDefault()
          goTo(event.key === 'Home' ? 0 : event.key === 'End' ? places.length - 1 : current.current + (event.key === 'ArrowRight' ? 1 : -1))
        }
      }}>
      {places.map((place, index) => {
        const isActive = index === active
        const photo = destinationPhoto(place.slug)
        return <article className={`cinema-slide${isActive ? ' is-active' : ''}`} key={place.slug} id={`slide-${place.slug}`}
          data-destination={place.slug} data-district={place.district.slug} role="group" aria-roledescription="slide"
          aria-label={t('cinema.slide', { current: index + 1, total: places.length })} aria-hidden={!isActive}>
          <motion.div className="cinema-slide-photo" layoutId={isActive && !reduced ? `destination-photo-${district}-${place.slug}` : undefined}
            transition={{ duration: motionTiming.slide, ease: cinematicEase }} style={{ borderRadius: 24 }}>
            <motion.div className="cinema-slide-parallax" animate={reduced ? undefined : { x: isActive ? '0%' : `${direction * 2}%`, scale: isActive ? 1 : 1.04 }} transition={{ duration: motionTiming.slide, ease: cinematicEase }}>
              <Photo url={photo?.url ?? place.image_url} alt={name(place)} category={place.category.slug} eager={Math.abs(index - active) <= 1} />
            </motion.div>
          </motion.div>
          <div className="cinema-slide-shade" />
          <span className="cinema-slide-number technical" aria-hidden="true">{String(index + 1).padStart(2, '0')} / {String(places.length).padStart(2, '0')}</span>
          <motion.div className="cinema-slide-copy" initial={false} animate={reduced ? undefined : { opacity: isActive ? 1 : 0.4, y: isActive ? 0 : 18 }}
            transition={{ duration: motionTiming.text, delay: isActive ? 0.12 : 0, ease: cinematicEase }}>
            <span className="cinema-category"><CategoryIcon slug={place.category.slug} size={15} />{name(place.category)}</span>
            <h3>{name(place)}</h3><p>{(language === 'mr' && place.description_mr) || place.description_en}</p>
            <button className="button cinema-explore" tabIndex={isActive ? 0 : -1} onClick={() => onOpen(place.slug)}>{t('cinema.location')}<ArrowRight size={18} /></button>
          </motion.div>
        </article>
      })}
    </motion.div>
    <div className="cinema-controls"><span className="technical" aria-live="polite" aria-atomic="true">{t('cinema.slide', { current: active + 1, total: places.length })}</span>
      <div className="cinema-progress" aria-hidden="true"><motion.span initial={false} animate={{ scaleX: (active + 1) / places.length }} transition={{ duration: reduced ? 0 : motionTiming.slide, ease: cinematicEase }} /></div>
      <div className="button-row"><button className="icon-button" aria-label={t('cinema.previous')} disabled={active === 0} onClick={() => goTo(current.current - 1)}><ArrowLeft size={19} /></button>
        <button className="icon-button" aria-label={t('cinema.next')} disabled={active === places.length - 1} onClick={() => goTo(current.current + 1)}><ArrowRight size={19} /></button></div>
    </div>
    <DestinationThumbnailGallery places={places} active={active} onSelect={(index) => goTo(index)} />
    {destinationPhoto(places[active].slug) && <p className="cinema-source"><a href={destinationPhoto(places[active].slug)!.source} target="_blank" rel="noreferrer">{t('cinema.photo')} · {destinationPhoto(places[active].slug)!.author} · {destinationPhoto(places[active].slug)!.license}</a></p>}
  </section>
}

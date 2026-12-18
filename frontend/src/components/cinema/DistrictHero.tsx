import { useRef } from 'react'
import { motion, useReducedMotion, useScroll, useTransform } from 'framer-motion'
import { ArrowDown, ArrowLeft, MapPin } from 'lucide-react'
import { useApp } from '../../context/app'
import { districtPhoto } from '../../services/districtPhotos'
import type { DestinationCard, DistrictSummary } from '../../types'
import { Photo } from '../PlaceCard'
import { cinematicEase, motionTiming } from './motion'

export function DistrictHero({ district, places, onBack }: { district: DistrictSummary; places: DestinationCard[]; onBack: () => void }) {
  const { t, name, language } = useApp()
  const ref = useRef<HTMLElement>(null)
  const reduced = useReducedMotion()
  const { scrollYProgress } = useScroll({ target: ref, offset: ['start start', 'end start'] })
  const parallax = useTransform(scrollYProgress, [0, 1], ['0%', '10%'])
  const photo = districtPhoto(district, places)
  const description = (language === 'mr' && district.description_mr) || district.description || t('dashboard.districtSubtitle', { district: name(district) })
  return <section ref={ref} className="district-hero" data-district={district.slug} aria-labelledby="district-title">
    <motion.div className="district-hero-photo" layoutId={reduced ? undefined : `district-photo-${district.slug}`}
      transition={{ duration: reduced ? 0 : motionTiming.district, ease: cinematicEase }} style={{ borderRadius: 28 }}>
      <motion.div className="district-parallax" style={reduced ? undefined : { y: parallax }}>
        <div className="district-ken-burns"><Photo url={photo?.url} alt={name(district)} category="nature" eager /></div>
      </motion.div>
    </motion.div>
    <div className="district-hero-shade" />
    <button className="district-back" onClick={onBack}><ArrowLeft size={17} />{t('cinema.allDistricts')}</button>
    <motion.div className="district-hero-copy" initial={reduced ? false : 'hidden'} animate="visible"
      variants={{ hidden: {}, visible: { transition: { staggerChildren: motionTiming.stagger, delayChildren: 0.22 } } }}>
      <motion.span className="eyebrow" variants={reveal}>{t('cinema.chapter')}</motion.span>
      <motion.h1 id="district-title" tabIndex={-1} variants={reveal}>{name(district)}</motion.h1>
      {language === 'en' && district.name_mr && <motion.span className="district-marathi" lang="mr" variants={reveal}>{district.name_mr}</motion.span>}
      <motion.p variants={reveal}>{description}</motion.p>
      <motion.div className="district-location" variants={reveal}><MapPin size={15} />{district.division ? `${district.division} · ` : ''}{t('map.maharashtra')}
        <span className="technical">{t('cinema.locations', { count: district.destination_count })}</span></motion.div>
      <motion.div className="hero-actions" variants={reveal}><a href="#district-destinations" className="button primary">{t('cinema.explore')}<ArrowDown size={17} /></a>
        <a href="#explore-map" className="button district-map-link"><MapPin size={17} />{t('cinema.map')}</a></motion.div>
    </motion.div>
    {photo?.source && <a className="cinema-credit" href={photo.source} target="_blank" rel="noreferrer">{photo.author} · {photo.license}</a>}
  </section>
}

const reveal = { hidden: { opacity: 0, y: 20 }, visible: { opacity: 1, y: 0, transition: { duration: motionTiming.text, ease: cinematicEase } } }

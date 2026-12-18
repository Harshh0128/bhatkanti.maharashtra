import { AnimatePresence, motion, useReducedMotion } from 'framer-motion'
import { ArrowDown, ArrowRight, Compass, MapPin, Mountain } from 'lucide-react'
import { useApp } from '../context/app'
import { destinationPhoto } from '../services/photos'
import type { Region } from '../services/regions'

const scenes = {
  all: { slug: 'rajgad-fort', name_en: 'Rajgad Fort', name_mr: 'राजगड किल्ला', district: { name_en: 'Pune', name_mr: 'पुणे' } },
  sahyadri: { slug: 'torna-fort', name_en: 'Torna Fort trail', name_mr: 'तोरणा किल्ल्याची वाट', district: { name_en: 'Pune', name_mr: 'पुणे' } },
  konkan: { slug: 'tarkarli-beach', name_en: 'Tarkarli Beach', name_mr: 'तारकर्ली समुद्रकिनारा', district: { name_en: 'Sindhudurg', name_mr: 'सिंधुदुर्ग' } },
  western: { slug: 'kaas-plateau', name_en: 'Kaas Plateau', name_mr: 'कास पठार', district: { name_en: 'Satara', name_mr: 'सातारा' } },
  marathwada: { slug: 'ellora-caves', name_en: 'Ellora Caves', name_mr: 'वेरूळ लेणी', district: { name_en: 'Chhatrapati Sambhajinagar', name_mr: 'छत्रपती संभाजीनगर' } },
  vidarbha: { slug: 'tadoba-andhari-tiger-reserve', name_en: 'Tadoba-Andhari Tiger Reserve', name_mr: 'ताडोबा-अंधारी व्याघ्र प्रकल्प', district: { name_en: 'Chandrapur', name_mr: 'चंद्रपूर' } },
  khandesh: { slug: 'toranmal', name_en: 'Toranmal', name_mr: 'तोरणमाळ', district: { name_en: 'Nandurbar', name_mr: 'नंदुरबार' } },
  temple: { slug: 'bhimashankar-temple', name_en: 'Bhimashankar Temple', name_mr: 'भीमाशंकर मंदिर', district: { name_en: 'Pune', name_mr: 'पुणे' } },
} as const

const categoryScenes: Record<string, keyof typeof scenes> = {
  forts: 'sahyadri', temples: 'temple', beaches: 'konkan', 'historical-places': 'marathwada', wildlife: 'vidarbha', nature: 'western', 'hill-stations': 'khandesh',
}

export function EditorialHero({ region, category, openPlace }: { region: Region; category: string; openPlace: (slug: string) => void }) {
  const { t, name } = useApp()
  const reduce = useReducedMotion()
  const scene = scenes[region === 'all' ? categoryScenes[category] ?? 'all' : region]
  const photo = destinationPhoto(scene.slug)!
  const label = name(scene)
  const regionKey = `editorial.regions.${region}`

  return <section className="editorial-hero" aria-labelledby="hero-title">
    <div className="hero-copy">
      <svg className="hero-contours" viewBox="0 0 384 190" fill="none" aria-hidden="true">
        {Array.from({ length: 8 }, (_, index) => <path key={index} pathLength="1" style={{ animationDelay: `${index * 40}ms` }}
          d={`M-20 ${114 + index * 13} Q44 ${54 + index * 14} 102 ${93 + index * 10} T220 ${85 + index * 7} Q287 ${29 + index * 10} 404 ${83 + index * 8}`} />)}
      </svg>
      <motion.div key={region} initial={reduce ? false : { opacity: 0, y: 9 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.32 }}>
        <span className="hero-badge"><Mountain size={15} />{region === 'all' ? t('editorial.tagline') : t(`${regionKey}.name`)}</span>
        <h1 id="hero-title">{t(`${regionKey}.title`)}<br /><em>{t(`${regionKey}.emphasis`)}</em></h1>
        <p>{t(`${regionKey}.text`)}</p>
      </motion.div>
      <div className="button-row hero-actions">
        <a className="button primary" href="#explore-map">{t('editorial.exploreMap')}<ArrowRight size={16} /></a>
        <a className="button secondary" href="#discover">{t('editorial.discoverMore')}<ArrowDown size={16} /></a>
      </div>
    </div>
    <figure className="hero-figure">
      <div className="hero-visual">
        <AnimatePresence initial={false}>
          <motion.img key={scene.slug} src={photo.url} alt="" loading="eager" decoding="async" fetchPriority="high"
            initial={reduce ? false : { opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: reduce ? 0 : 0.55 }} />
        </AnimatePresence>
        <a className="hero-credit" href={photo.source} target="_blank" rel="noreferrer" aria-label={`${t('editorial.photoCredit')} · ${photo.author}, ${photo.license}`}>© {photo.author}</a>
      </div>
      <button className="hero-photo-action" onClick={() => openPlace(scene.slug)} aria-label={`${t('editorial.visit')} · ${label}`}>
        <span className="hero-action-icon"><Compass size={21} strokeWidth={1.6} /></span>
        <span><small>{t('editorial.featuredPlace')}</small><strong>{t('editorial.visit')}</strong></span>
        <ArrowRight size={17} />
      </button>
      <figcaption className="hero-caption">
        <span><MapPin size={14} />{name(scene.district)}</span>
        <strong>{label}</strong>
      </figcaption>
    </figure>
  </section>
}

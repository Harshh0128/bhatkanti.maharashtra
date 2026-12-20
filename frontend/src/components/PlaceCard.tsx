import { useEffect, useState } from 'react'
import { motion } from 'framer-motion'
import { ArrowRight, Castle, Droplets, Footprints, Heart, Landmark, MapPin, Mountain, Navigation, Palmtree, PawPrint, Sparkles, Star, TreePine } from 'lucide-react'
import { useApp } from '../context/app'
import { directions, safeUrl } from '../services/api'
import { destinationPhoto } from '../services/photos'
import { districtPhoto } from '../services/districtPhotos'
import type { DestinationCard } from '../types'

const icons = {
  forts: Castle, temples: Landmark, waterfalls: Droplets, beaches: Palmtree, 'hill-stations': Mountain,
  'historical-places': Landmark, wildlife: PawPrint, museums: Landmark, nature: TreePine, adventure: Footprints, 'hidden-gems': Sparkles,
}

export function CategoryIcon({ slug, size = 16 }: { slug: string; size?: number }) {
  const Icon = icons[slug as keyof typeof icons] ?? MapPin
  return <Icon size={size} aria-hidden="true" />
}

export function Photo({ url, alt, category, eager = false, fallback, onReferenceChange }: {
  url?: string | null; alt: string; category: string; eager?: boolean;
  fallback?: { url: string; label: string };
  onReferenceChange?: (isReference: boolean) => void;
}) {
  const [failed, setFailed] = useState<string[]>([])
  const primary = safeUrl(url)
  const secondary = safeUrl(fallback?.url)
  const src = [primary, secondary].find((candidate) => candidate && !failed.includes(candidate))
  const isReference = !!src && src === secondary && src !== primary
  useEffect(() => { onReferenceChange?.(isReference) }, [isReference, onReferenceChange])
  if (src) return <><img src={src} alt={isReference ? fallback!.label : alt} loading={eager ? 'eager' : 'lazy'} decoding="async"
    onError={() => setFailed((previous) => [...previous, src])} />
    {isReference && alt && <span className="photo-reference-label">{fallback!.label}</span>}</>
  return <div className={`photo-placeholder photo-${category}`} role="img" aria-label={alt || undefined} aria-hidden={!alt || undefined}>
    <CategoryIcon slug={category} size={31} />{alt && <span>{alt}</span>}
  </div>
}

export function DestinationPhoto({ place, eager = false, decorative = false, onReferenceChange }: {
  place: DestinationCard; eager?: boolean; decorative?: boolean; onReferenceChange?: (isReference: boolean) => void;
}) {
  const { name, t } = useApp()
  const reference = districtPhoto(place.district)
  return <Photo url={destinationPhoto(place.slug)?.url ?? place.image_url} alt={decorative ? '' : name(place)} category={place.category.slug} eager={eager}
    onReferenceChange={onReferenceChange}
    fallback={reference ? { url: reference.url, label: t('ui.districtPhoto', { district: name(place.district) }) } : undefined} />
}

export function FavouriteButton({ place }: { place: DestinationCard }) {
  const { t, favourites, favouritesLoading, toggleFavourite } = useApp()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const saved = favourites.some(({ id }) => id === place.id)
  const label = t(saved ? 'dashboard.removeFavourite' : 'dashboard.addFavourite')
  async function toggle() {
    setBusy(true)
    setError('')
    try { await toggleFavourite(place) } catch (error) { setError((error as Error).message) } finally { setBusy(false) }
  }
  return <><motion.button className={`icon-button favourite${saved ? ' saved' : ''}`} title={label} whileTap={{ scale: 0.88 }}
    aria-label={label} aria-pressed={saved} disabled={busy || favouritesLoading} onClick={() => void toggle()}><Heart size={18} fill={saved ? 'currentColor' : 'none'} /></motion.button>
    {error && <span className="inline-error" role="alert">{error}</span>}</>
}

export function PlaceCard({ place, active, onSelect, onDetails, compact, index = 0 }: {
  place: DestinationCard; active?: boolean; onSelect?: () => void; onDetails: () => void; compact?: boolean; index?: number;
}) {
  const { t, name, language } = useApp()
  const image = <DestinationPhoto place={place} />
  return <motion.article data-card={place.slug} className={`place-card${compact ? ' card-compact' : ' postcard'}${active ? ' card-selected' : ''}`} initial={{ opacity: 0, y: 10 }}
    animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.22, delay: Math.min(index, 5) * 0.035 }}>
    {compact ? <div className="place-photo">{image}</div>
      : <button className="place-photo" onClick={onDetails} aria-label={`${t('editorial.visit')} · ${name(place)}`}>{image}</button>}
    <div className="place-copy">
      <div className="place-category"><CategoryIcon slug={place.category.slug} size={13} />{name(place.category)}{place.is_hidden_gem && <Sparkles size={13} aria-label={t('dashboard.hiddenGemBadge')} />}</div>
      <h3>{onSelect ? <button onClick={onSelect} aria-pressed={!!active} title={t('ui.showOnMap')}>{name(place)}</button> : <button onClick={onDetails}>{name(place)}</button>}</h3>
      <div className="place-location"><MapPin size={13} />{name(place.district)}{place.taluka ? ` · ${name(place.taluka)}` : ''}</div>
      <p>{(language === 'mr' && place.description_mr) || place.description_en}</p>
      {place.average_rating != null && place.review_count > 0 && <div className="rating"><Star size={14} />{place.average_rating.toFixed(1)} · {t('ui.reviewCount', { count: place.review_count })}</div>}
      <div className="place-actions">
        <button onClick={onDetails}>{t('editorial.visit')} <ArrowRight size={15} /></button>
        {place.coordinates_verified && <a href={directions(place)} target="_blank" rel="noreferrer" aria-label={`${t('dashboard.getDirections')} · ${name(place)}`} title={t('dashboard.getDirections')}><Navigation size={15} /></a>}
      </div>
    </div>
    <div className="place-save"><FavouriteButton place={place} /></div>
  </motion.article>
}

import { useEffect, useRef } from 'react'
import { useReducedMotion } from 'framer-motion'
import { useApp } from '../../context/app'
import { destinationPhoto } from '../../services/photos'
import type { DestinationCard } from '../../types'
import { Photo } from '../PlaceCard'

export function DestinationThumbnailGallery({ places, active, onSelect }: { places: DestinationCard[]; active: number; onSelect: (index: number) => void }) {
  const { t, name } = useApp()
  const reduced = useReducedMotion()
  const ref = useRef<HTMLDivElement>(null)
  useEffect(() => {
    const track = ref.current
    const item = track?.children[active] as HTMLElement | undefined
    if (!track || !item) return
    // Move this rail only, never the page or the main carousel.
    if (item.offsetLeft < track.scrollLeft || item.offsetLeft + item.offsetWidth > track.scrollLeft + track.clientWidth) {
      track.scrollTo({ left: item.offsetLeft - (track.clientWidth - item.offsetWidth) / 2, behavior: reduced ? 'instant' : 'smooth' })
    }
  }, [active, reduced])
  return <div className="destination-thumbnails custom-scrollbar" ref={ref} role="group" aria-label={t('cinema.thumbnails')}>
    {places.map((place, index) => <button key={place.slug} aria-label={t('cinema.select', { name: name(place) })} aria-pressed={index === active}
      aria-controls={`slide-${place.slug}`} onClick={() => onSelect(index)}>
      <Photo url={destinationPhoto(place.slug)?.url ?? place.image_url} alt="" category={place.category.slug} />
      <span>{name(place)}</span>
    </button>)}
  </div>
}

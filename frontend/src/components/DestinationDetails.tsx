import { lazy, Suspense, useState, type FormEvent } from 'react'
import { motion, useReducedMotion } from 'framer-motion'
import { ArrowUpRight, ExternalLink, MapPin, Navigation, Plus, Star } from 'lucide-react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { useApp } from '../context/app'
import { useResource } from '../hooks/data'
import { api, directions, query, safeUrl } from '../services/api'
import { destinationPhoto } from '../services/photos'
import { districtPhoto } from '../services/districtPhotos'
import type { DestinationDetail, TripItem } from '../types'
import { DestinationPhoto, FavouriteButton, Photo } from './PlaceCard'
import { DetailDrawer, Failure, Loading } from './common'
import { Reviews } from './Reviews'
import { cinematicEase, motionTiming } from './cinema/motion'

const LocationMap = lazy(() => import('../maps/LocationMap'))

function TripAdder({ place, onClose }: { place: DestinationDetail; onClose: () => void }) {
  const { t, user } = useApp()
  const navigate = useNavigate()
  const trips = useResource<TripItem[]>(user ? '/trips' : null)
  const [tripId, setTripId] = useState('')
  const [busy, setBusy] = useState(false)
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')

  async function add(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const trip = trips.data?.find((item) => String(item.id) === tripId)
    if (!trip || trip.destinations.some((stop) => stop.destination_id === place.id)) return
    setBusy(true)
    setError('')
    try {
      const current = await api<TripItem>(`/trips/${trip.id}`)
      const stops = current.destinations.map(({ destination_id, visit_order, notes }) => ({ destination_id, visit_order, notes }))
      if (!stops.some((stop) => stop.destination_id === place.id)) {
        await api(`/trips/${trip.id}`, { method: 'PUT', body: { destinations: [...stops, { destination_id: place.id, visit_order: stops.length + 1 }] } })
      }
      setNotice(t('detail.addedToTrip'))
      trips.retry()
    } catch (error) { setError((error as Error).message) } finally { setBusy(false) }
  }

  return <div className="trip-adder">
    {trips.loading && <Loading />}
    {trips.error && <Failure message={trips.error.message} retry={trips.retry} />}
    {user && !!trips.data?.length && <form className="button-row" onSubmit={add}>
      <select aria-label={t('ui.selectTrip')} value={tripId} onChange={(event) => { setTripId(event.target.value); setNotice('') }} required><option value="">{t('ui.selectTrip')}</option>
        {trips.data.map((trip) => <option key={trip.id} value={trip.id} disabled={trip.destinations.some((stop) => stop.destination_id === place.id)}>{trip.trip_name}</option>)}
      </select>
      <button className="button primary" disabled={busy || !tripId || !!notice}>{t('detail.addToTrip')}</button>
    </form>}
    <button className="button secondary" onClick={() => {
      const to = `/trips${query({ add: place.slug })}`
      navigate(user ? to : `/account${query({ next: to })}`)
      onClose()
    }}>{t(user ? 'ui.createNewTrip' : 'nav.signIn')}</button>
    {notice && <p role="status">{notice}</p>}{error && <Failure message={error} />}
  </div>
}

export function DestinationDetails({ slug, onClose, onOpen }: { slug: string; onClose: () => void; onOpen: (slug: string) => void }) {
  const { t, name, language } = useApp()
  const [params] = useSearchParams()
  const reduced = useReducedMotion()
  const sharedPhoto = params.get('slide') === slug && params.get('district') && !reduced ? `destination-photo-${params.get('district')}-${slug}` : undefined
  const result = useResource<DestinationDetail>(`/destinations/${encodeURIComponent(slug)}`)
  const [adding, setAdding] = useState(false)
  const [showingReference, setShowingReference] = useState(false)
  const place = result.data
  const history = place && ((language === 'mr' && place.historical_information_mr) || place.historical_information)
  const description = place && ((language === 'mr' && place.description_mr) || place.description_en)
  const source = safeUrl(place?.source_url)
  const cover = destinationPhoto(slug)
  const photoCredit = showingReference && place ? districtPhoto(place.district) : cover
  const fields = place ? [
    ['detail.openingHours', [place.opening_time, place.closing_time].filter(Boolean).join(' – ')],
    ['detail.entryFee', place.entry_fee], ['detail.bestSeason', place.best_time_to_visit],
    ['detail.travelInfo', place.travel_information], ['detail.accessibility', place.accessibility_information],
    ['detail.coordinates', place.coordinates_verified ? `${place.latitude.toFixed(5)}, ${place.longitude.toFixed(5)}` : t('ui.coordinatesPending')],
  ].filter(([, value]) => value != null && value !== '') : []
  return <DetailDrawer title={place ? name(place) : t('editorial.visit')} onClose={onClose}>
    {result.loading && <Loading />}
    {result.error && <Failure message={result.error.message} retry={result.retry} />}
    {place && <>
      <div className="detail-context"><MapPin size={16} />{name(place.district)}{place.taluka && ` · ${name(place.taluka)}`} · {name(place.category)}
        {place.average_rating != null && place.review_count > 0 && <span className="rating"><Star size={15} />{place.average_rating.toFixed(1)} · {t('ui.reviewCount', { count: place.review_count })}</span>}
      </div>
      <div className="detail-gallery">
        {(cover || !place.images.length || sharedPhoto) && <figure><motion.div className="detail-shared-photo" layoutId={sharedPhoto} style={{ borderRadius: 20 }} transition={{ duration: motionTiming.slide, ease: cinematicEase }}><DestinationPhoto key={slug} place={place} eager onReferenceChange={setShowingReference} /></motion.div>
          {photoCredit ? <figcaption><a href={photoCredit.source} target="_blank" rel="noreferrer">{photoCredit.author} · {photoCredit.license}</a></figcaption>
            : place.image_attribution && <figcaption>{place.image_attribution}{place.image_license && ` · ${place.image_license}`}</figcaption>}
        </figure>}
        {place.images.filter((image) => !(cover || sharedPhoto) || image.image_url !== place.image_url).map((image) => <figure key={image.id}>
          <Photo url={image.image_url} alt={(language === 'mr' && image.caption_mr) || image.caption_en || name(place)} category={place.category.slug} />
          <figcaption>{image.attribution}{image.license && ` · ${image.license}`}{safeUrl(image.source_url) && <> · <a href={safeUrl(image.source_url)} target="_blank" rel="noreferrer">{t('detail.source')}</a></>}</figcaption>
        </figure>)}
      </div>
      <div className="button-row detail-actions"><FavouriteButton place={place} />
        <button className="button primary" aria-expanded={adding} onClick={() => setAdding((value) => !value)}><Plus size={16} />{t('detail.addToTrip')}</button>
        {place.coordinates_verified && <a className="button secondary" href={directions(place)} target="_blank" rel="noreferrer"><Navigation size={16} />{t('dashboard.getDirections')}</a>}
      </div>
      {adding && <TripAdder place={place} onClose={() => setAdding(false)} />}
      <section className="detail-section"><h3>{t('detail.overview')}</h3><p className="preserve-lines">{description}</p></section>
      {history && history !== description && <section className="detail-section"><h3>{t('detail.historyCulture')}</h3><p className="preserve-lines">{history}</p></section>}
      {!!fields.length && <section className="detail-section"><h3>{t('detail.visitInfo')}</h3><dl className="visit-grid">
        {fields.map(([label, value]) => <div key={label}><dt>{t(label!)}</dt><dd className={label === 'detail.coordinates' && place.coordinates_verified ? 'technical' : undefined}>{value}</dd></div>)}
      </dl></section>}
      {place.coordinates_verified && <section className="detail-section"><h3>{t('detail.locationMap')}</h3>
        <Suspense fallback={<Loading />}><LocationMap title={name(place)} latitude={place.latitude} longitude={place.longitude} /></Suspense>
      </section>}
      {!!place.nearby_destinations.length && <section className="detail-section"><h3>{t('detail.nearbyAttractions')}</h3><ul className="nearby-list">
        {place.nearby_destinations.map((item) => <li key={item.id}><button className="text-link" onClick={() => onOpen(item.slug)}>{name(item)} <ArrowUpRight size={15} /></button></li>)}
      </ul></section>}
      {(source || place.last_verified_at) && <section className="detail-section"><h3>{t('detail.provenance')}</h3>
        {source && <p>{t('detail.source')} · <a className="text-link" target="_blank" rel="noreferrer" href={source}>{place.source_name || new URL(source).hostname} <ExternalLink size={14} /></a></p>}
        {place.last_verified_at && <p>{t('detail.verifiedOn')} · {place.last_verified_at}</p>}
      </section>}
    </>}
    <Reviews key={slug} slug={slug} onChanged={result.retry} />
  </DetailDrawer>
}

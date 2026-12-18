import { useState, type FormEvent } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { ArrowDown, ArrowUp, CalendarDays, MapPin, Navigation, Plus, Search, Trash2, X } from 'lucide-react'
import { useApp } from '../context/app'
import { useDebounced, useResource } from '../hooks/data'
import { api, directions, query } from '../services/api'
import type { DestinationCard, DestinationDetail, DestinationListResponse, TripItem } from '../types'
import { Failure, Loading } from '../components/common'

type Stop = { place: DestinationCard; notes?: string | null }

function TripEditor({ initial, adding, onSave, onDelete, onCancel }: {
  initial?: TripItem; adding?: DestinationCard; onSave: (trip: TripItem) => void; onDelete: () => void; onCancel: () => void;
}) {
  const { t, name } = useApp()
  const [stops, setStops] = useState<Stop[]>(() => {
    const saved = initial?.destinations.map((stop) => ({ place: stop.destination, notes: stop.notes })) ?? []
    return adding && !saved.some((stop) => stop.place.id === adding.id) ? [...saved, { place: adding }] : saved
  })
  const [search, setSearch] = useState('')
  const debounced = useDebounced(search.trim())
  const results = useResource<DestinationListResponse>(debounced.length >= 2 && debounced === search.trim() ? `/destinations${query({ q: debounced, page_size: 8 })}` : null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  function move(index: number, offset: number) {
    const reordered = [...stops]
    const [stop] = reordered.splice(index, 1)
    reordered.splice(index + offset, 0, stop)
    setStops(reordered)
  }

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    setBusy(true)
    setError('')
    try {
      const trip = await api<TripItem>(initial ? `/trips/${initial.id}` : '/trips', {
        method: initial ? 'PUT' : 'POST', body: {
          trip_name: String(data.get('trip_name')).trim(), start_date: data.get('start_date') || null,
          end_date: data.get('end_date') || null, notes: data.get('notes') || null,
          destinations: stops.map(({ place, notes }, index) => ({ destination_id: place.id, visit_order: index + 1, notes })),
        },
      })
      onSave(trip)
    } catch (error) { setError((error as Error).message) } finally { setBusy(false) }
  }

  async function removeTrip() {
    if (!initial || !window.confirm(t('ui.deleteTrip'))) return
    setBusy(true)
    setError('')
    try { await api(`/trips/${initial.id}`, { method: 'DELETE' }); onDelete() }
    catch (error) { setError((error as Error).message) } finally { setBusy(false) }
  }

  return <form className="surface editor-panel stack-form" onSubmit={save}>
    <h2>{initial?.trip_name ?? t('trips.createTrip')}</h2>
    <label>{t('trips.tripName')}<input name="trip_name" defaultValue={initial?.trip_name} required minLength={2} maxLength={160} /></label>
    <div className="form-grid"><label>{t('trips.startDate')}<input type="date" name="start_date" defaultValue={initial?.start_date ?? ''} /></label>
      <label>{t('trips.endDate')}<input type="date" name="end_date" defaultValue={initial?.end_date ?? ''} /></label></div>
    <label>{t('trips.notes')}<textarea name="notes" defaultValue={initial?.notes ?? ''} maxLength={2000} rows={2} /></label>
    <h3>{t('ui.itinerary')}</h3>
    {!stops.length && <p className="muted">{t('ui.noStops')}</p>}
    <ol className="trip-stops">{stops.map(({ place }, index) => <li key={place.id}>
      <span className="stop-number">{index + 1}</span><span><strong>{name(place)}</strong><small>{name(place.district)}</small></span>
      <div className="stop-controls">
        {place.coordinates_verified && <a className="icon-button" href={directions(place)} target="_blank" rel="noreferrer" aria-label={`${t('dashboard.getDirections')} · ${name(place)}`}><Navigation size={15} /></a>}
        <button type="button" className="icon-button" aria-label={t('trips.moveUp')} disabled={index === 0} onClick={() => move(index, -1)}><ArrowUp size={16} /></button>
        <button type="button" className="icon-button" aria-label={t('trips.moveDown')} disabled={index === stops.length - 1} onClick={() => move(index, 1)}><ArrowDown size={16} /></button>
        <button type="button" className="icon-button" aria-label={t('trips.removeStop')} onClick={() => setStops(stops.filter((item) => item.place.id !== place.id))}><X size={16} /></button>
      </div>
    </li>)}</ol>
    <label className="search-field"><Search size={17} /><input aria-label={t('ui.searchPlaces')} placeholder={t('ui.addStop')} value={search} maxLength={120} onChange={(event) => setSearch(event.target.value)} onKeyDown={(event) => { if (event.key === 'Enter') event.preventDefault() }} /></label>
    {results.loading && <Loading />}
    {results.error && <Failure message={results.error.message} retry={results.retry} />}
    {results.data && <ul className="trip-results">{results.data.items.map((place) => <li key={place.id}><button type="button" className="button secondary small" disabled={stops.some((item) => item.place.id === place.id)} onClick={() => { setStops([...stops, { place }]); setSearch('') }}><Plus size={15} />{name(place)}</button></li>)}</ul>}
    {results.data?.total === 0 && <p>{t('search.noResults')}</p>}
    <p className="muted">{t('trips.routingNote')}</p>
    <div className="button-row"><button className="button primary" disabled={busy}>{t('trips.saveTrip')}</button>
      <button type="button" className="button secondary" onClick={onCancel}>{t('ui.cancel')}</button>
      {initial && <button type="button" className="button danger" disabled={busy} onClick={() => void removeTrip()}><Trash2 size={16} />{t('trips.deleteTrip')}</button>}
    </div>
    {error && <Failure message={error} />}
  </form>
}

export default function Trips() {
  const { t, user, checkingUser } = useApp()
  const [params, setParams] = useSearchParams()
  const add = params.get('add')
  const trip = params.get('trip')
  const trips = useResource<TripItem[]>(user ? '/trips' : null)
  const selected = useResource<TripItem>(user && trip && trip !== 'new' ? `/trips/${encodeURIComponent(trip)}` : null)
  const adding = useResource<DestinationDetail>(user && add ? `/destinations/${encodeURIComponent(add)}` : null)
  const [message, setMessage] = useState('')

  function edit(id?: string | number) {
    const next = new URLSearchParams(params)
    if (id) next.set('trip', String(id))
    else { next.delete('trip'); next.delete('add') }
    setMessage('')
    setParams(next)
  }

  return <main id="content" className="page-width secondary-page">
    <div className="secondary-heading"><CalendarDays size={26} /><h1>{t('trips.title')}</h1></div>
    <p className="muted">{t('trips.subtitle')}</p>
    {checkingUser ? <Loading /> : !user ? <div className="surface editor-panel"><p>{t('trips.signInRequired')}</p>
      <Link className="button primary" to={`/account${query({ next: add ? `/trips${query({ add })}` : undefined })}`}>{t('nav.signIn')}</Link></div>
      : <div className="work-grid">
        <section className="surface editor-panel trip-panel"><button className="button primary" onClick={() => edit('new')}><Plus size={18} />{t('trips.createTrip')}</button>
          {trips.loading && <Loading />}{trips.error && <Failure message={trips.error.message} retry={trips.retry} />}
          {trips.data?.length === 0 && <p className="muted">{t('trips.noTrips')}</p>}
          <ul className="record-list">{trips.data?.map((item) => <li key={item.id}><button aria-pressed={trip === String(item.id)} onClick={() => edit(item.id)}>
            <strong>{item.trip_name}</strong><span><MapPin size={14} />{t('dashboard.availableCount', { count: item.destinations.length })}</span>
          </button></li>)}</ul>
        </section>
        <div>
          {message && <p className="message" role="status">{message}</p>}
          {(selected.loading || adding.loading) && <Loading />}
          {selected.error && <Failure message={selected.error.message} retry={selected.retry} />}
          {adding.error && <Failure message={adding.error.message} retry={adding.retry} />}
          {(trip || add) && !selected.loading && !adding.loading && !selected.error && <TripEditor key={`${trip}/${add}/${selected.data?.updated_at}`} initial={selected.data} adding={adding.data} onCancel={() => edit()}
            onSave={(item) => { setParams({ trip: String(item.id) }, { replace: true }); trips.retry(); selected.retry(); setMessage(t('ui.informationSaved')) }}
            onDelete={() => { edit(); trips.retry() }} />}
        </div>
      </div>}
  </main>
}

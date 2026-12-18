import { useEffect, useMemo, useState } from 'react'
import { Link, useLocation, useSearchParams } from 'react-router-dom'
import { ArrowRight, ChevronLeft, ChevronRight, Compass, Layers3, MapPin, Search, SlidersHorizontal } from 'lucide-react'
import { useApp } from '../context/app'
import { useDebounced, useResource } from '../hooks/data'
import { query, type Params } from '../services/api'
import { RegionMap } from '../maps/RegionMap'
import { CategoryIcon, PlaceCard } from '../components/PlaceCard'
import { Failure } from '../components/common'
import { EditorialHero } from '../components/EditorialHero'
import { RegionRibbon } from '../components/RegionRibbon'
import { DistrictHero } from '../components/cinema/DistrictHero'
import { DistrictDirectory } from '../components/cinema/DistrictDirectory'
import { DestinationCarousel } from '../components/cinema/DestinationCarousel'
import { useDistrictTransition } from '../components/cinema/DistrictTransition'
import { loadDistrictPlaces } from '../services/districtPlaces'
import { districtsInRegion, loadEditorialPicks, loadRegionalDestinations, parseRegion, type Region } from '../services/regions'
import type { Category, CoverageReport, DestinationCard, DestinationDetail, DestinationListResponse, DistrictDetail, DistrictSummary, DistrictTalukaGeoJsonResponse, MaharashtraGeoJsonResponse } from '../types'

const size = 12
const editorialCategories = new Set(['forts', 'temples', 'historical-places', 'beaches', 'hill-stations', 'wildlife'])
const editorialPicks: Record<Region, string[]> = {
  all: ['rajgad-fort', 'tarkarli-beach', 'ellora-caves', 'tadoba-andhari-tiger-reserve'],
  sahyadri: ['torna-fort', 'rajgad-fort', 'mulshi-dam', 'harihar-fort'],
  konkan: ['tarkarli-beach', 'bandra-fort', 'global-vipassana-pagoda', 'phansad-wildlife-sanctuary'],
  western: ['kaas-plateau', 'bhimashankar-temple', 'vasota-fort', 'mulshi-dam'],
  marathwada: ['ellora-caves', 'siddheshwar-and-ratneshwar-temple-latur', 'ajanta-caves', 'bibi-ka-maqbara'],
  vidarbha: ['tadoba-andhari-tiger-reserve', 'ambazari-lake', 'painganga-wildlife-sanctuary'],
  khandesh: ['toranmal', 'yashwant-lake-toranmal'],
}

export default function Explore() {
  const { t, name, language } = useApp()
  const enterDistrict = useDistrictTransition()
  const { pathname, hash } = useLocation()
  const isExplore = pathname === '/'
  const hidden = pathname === '/hidden-gems'
  const [params, setParams] = useSearchParams()
  const region = parseRegion(params.get('region'))
  const district = params.get('district') || undefined
  const taluka = district ? params.get('taluka') || undefined : undefined
  const category = params.get('category') || ''
  const sortParam = params.get('sort')
  const sort = sortParam === 'name' || sortParam === 'rating' ? sortParam : 'featured'
  const text = params.get('q') || ''
  const parsedPage = Number(params.get('page'))
  const page = Number.isSafeInteger(parsedPage) && parsedPage > 0 ? parsedPage : 1
  const active = params.get('place') || undefined
  const [draft, setDraft] = useState(text)
  const debounced = useDebounced(draft.trim())

  const showHero = isExplore && !district
  const regional = region !== 'all' && !district
  const state = useResource<MaharashtraGeoJsonResponse>(isExplore ? '/maps/maharashtra' : null, true)
  const districts = useResource<DistrictSummary[]>('/districts')
  const districtInfo = useResource<DistrictDetail>(district ? `/districts/${encodeURIComponent(district)}` : null)
  const districtMap = useResource<DistrictTalukaGeoJsonResponse>(isExplore && district ? `/maps/district/${encodeURIComponent(district)}` : null, true)
  const categories = useResource<Category[]>('/categories')
  const coverage = useResource<CoverageReport>(isExplore ? '/coverage' : null)
  const selected = useResource<DestinationDetail>(active && taluka ? `/destinations/${encodeURIComponent(active)}` : null)
  const regionDistricts = useMemo(() => region === 'all' ? undefined : districtsInRegion(districts.data ?? [], region).map(({ slug }) => slug), [districts.data, region])

  const featured = showHero && region === 'all' && !text && !category && sort === 'featured'
  const filters = {
    district, taluka, category: category === 'hidden-gems' ? undefined : category, q: text, sort,
    featured: featured || undefined, hidden_gem: hidden || category === 'hidden-gems' || undefined,
  }
  const search = query({ ...filters, page, page_size: size })
  const regionalSearch = new URLSearchParams(search)
  regionDistricts?.forEach((slug) => regionalSearch.append('member', slug))
  const regularPlaces = useResource<DestinationListResponse>(regional ? null : `/destinations${search}`)
  const regionalPlaces = useResource<DestinationListResponse>(regional && districts.data ? regionalSearch.toString() : null, false, loadRegionalDestinations)
  const places = regional ? { ...regionalPlaces, loading: districts.loading || regionalPlaces.loading } : regularPlaces
  const markers = useResource<DestinationListResponse>(isExplore && taluka ? `/destinations${query({ ...filters, page_size: 100 })}` : null)
  const picks = useResource<DestinationCard[]>(showHero && !category && !text ? editorialPicks[region].join(',') : null, true, loadEditorialPicks)
  const districtPlaces = useResource<DestinationCard[]>(isExplore && district && !taluka ? `/destinations${query({ district, page_size: 100 })}` : null, true, loadDistrictPlaces)

  useEffect(() => {
    if (hash !== '#explore-map' && hash !== '#discover') return
    const frame = window.requestAnimationFrame(() => document.getElementById(hash.slice(1))?.scrollIntoView())
    return () => window.cancelAnimationFrame(frame)
  }, [pathname, hash])

  function change(next: Params, replace = false) {
    setParams((previous) => {
      const result = new URLSearchParams(previous)
      for (const [key, value] of Object.entries(next)) {
        if (value === undefined || value === '' || value === null) result.delete(key)
        else result.set(key, String(value))
      }
      return result
    }, { replace, preventScrollReset: true })
  }

  const [draftBaseline, setDraftBaseline] = useState(text)
  if (text !== draftBaseline) {
    setDraftBaseline(text)
    if (text !== draft.trim()) setDraft(text)
  }
  useEffect(() => {
    if (debounced !== text && debounced === draft.trim()) {
      setParams((previous) => {
        const next = new URLSearchParams(previous)
        if (debounced) next.set('q', debounced)
        else next.delete('q')
        next.delete('page')
        next.delete('place')
        return next
      }, { replace: true, preventScrollReset: true })
    }
  }, [debounced, draft, text, setParams])

  const districtName = districtInfo.data ? name(districtInfo.data) : districtMap.data ? name(districtMap.data.district) : district
  const talukaItems = districtMap.data?.talukas ?? districtInfo.data?.talukas
  const currentTaluka = talukaItems?.find((item) => item.slug === taluka)
  const talukaName = currentTaluka ? name(currentTaluka) : taluka
  const resolvedDistrict = districtInfo.data?.slug ?? districtMap.data?.district.slug ?? district
  const districtRecord = districtInfo.data ?? districts.data?.find((item) => item.slug === resolvedDistrict || item.aliases.includes(district ?? ''))
  const cinematicPlaces = useMemo(() => (districtPlaces.data ?? []).filter((place) => place.district.slug === resolvedDistrict), [districtPlaces.data, resolvedDistrict])
  useEffect(() => {
    if (!district || resolvedDistrict === district) return
    setParams((previous) => {
      const next = new URLSearchParams(previous)
      if (resolvedDistrict) next.set('district', resolvedDistrict)
      return next
    }, { replace: true, preventScrollReset: true })
  }, [district, resolvedDistrict, setParams])

  const subtitle = talukaName ? t('dashboard.talukaSubtitle', { taluka: talukaName, district: districtName ?? '' })
    : districtName ? (language === 'mr' && districtInfo.data?.description_mr) || districtInfo.data?.description || t('dashboard.districtSubtitle', { district: districtName })
      : t(region === 'all' ? hidden ? 'editorial.gemsText' : isExplore ? 'dashboard.featuredDescription' : 'editorial.catalogText' : `editorial.regions.${region}.text`)
  const markerPlaces = useMemo(() => {
    const visible = markers.data?.items ?? places.data?.items ?? []
    const selectedPlace = selected.data
    if (selectedPlace?.district.slug === resolvedDistrict && selectedPlace?.taluka?.slug === taluka && !visible.some((place) => place.slug === active)) {
      return [...visible, selectedPlace!]
    }
    return visible
  }, [active, markers.data, places.data, resolvedDistrict, selected.data, taluka])

  const [scrollTo, setScrollTo] = useState('')
  useEffect(() => {
    if (!scrollTo || !places.data?.items.some((item) => item.slug === scrollTo)) return
    const element = document.querySelector(`[data-card="${CSS.escape(scrollTo)}"]`)
    element?.scrollIntoView({ block: 'nearest' })
    setScrollTo('')
  }, [places.data, scrollTo])

  function selectMarker(slug: string) {
    const position = markers.data?.items.findIndex((place) => place.slug === slug) ?? -1
    setScrollTo(slug)
    change(position >= 0 ? { place: slug, page: Math.floor(position / size) + 1 } : { place: slug, detail: slug })
  }

  function selectGeography(next: Params) {
    setDraft('')
    change({ category: '', q: '', page: '', sort: '', place: '', detail: '', slide: '', ...next })
  }

  function chooseDistrict(slug?: string, origin?: Element | null) {
    const commit = () => selectGeography({ district: slug, taluka: '', ...(slug && regionDistricts && !regionDistricts.includes(slug) ? { region: '' } : {}) })
    if (slug) enterDistrict(slug, commit, origin)
    else { commit(); requestAnimationFrame(() => document.getElementById('explore-map')?.scrollIntoView({ behavior: 'instant' })) }
  }

  const number = new Intl.NumberFormat(language === 'mr' ? 'mr-IN' : 'en-IN')
  const regionName = t(`editorial.regions.${region}.name`)
  const title = talukaName ?? districtName ?? t(hidden ? 'nav.hiddenGems' : isExplore ? 'dashboard.exploreMaharashtra' : 'ui.allPlaces')
  const browseParams = query({ region: region === 'all' ? '' : region, district, taluka, category, q: text })
  const selectedCategory = categories.data?.find((item) => item.slug === category)
  const shelf = (picks.data?.length ? picks.data : places.data?.items ?? []).slice(0, 4)
  const openPlace = (slug: string) => change({ detail: slug, place: taluka ? slug : '' })
  const chooseCategory = (slug: string) => change({ category: slug, sort: sort === 'rating' ? '' : sort, page: '', place: '' })

  const results = <section className={isExplore ? 'dashboard surface' : 'catalog-results'} aria-label={t('search.destinationsGroup')}>
        <div className="dashboard-header">
          {isExplore && <><div className="dashboard-title"><Compass size={24} strokeWidth={1.65} /><h2>{regional ? regionName : title}</h2></div>
            <p className="dashboard-description">{subtitle}</p></>}
          <label className="search-field dashboard-search"><Search size={17} /><input aria-label={t('ui.filter')} placeholder={t('search.dashboardPlaceholder')} maxLength={120} value={draft} onChange={(event) => setDraft(event.target.value)} /></label>
          <div className="category-bar" aria-label={t('search.categoriesGroup')}>
            <button className="pill" aria-pressed={!category} onClick={() => chooseCategory('')}>{t('dashboard.allCategories')}</button>
            {categories.data?.map((item) => <button className="pill" key={item.slug} aria-pressed={category === item.slug} onClick={() => chooseCategory(item.slug)}><CategoryIcon slug={item.slug} size={14} />{name(item)}</button>)}
          </div>
          {categories.error && <Failure message={t('dashboard.errorTitle')} retry={categories.retry} />}
          {districtInfo.error && <Failure message={districtInfo.error.message} retry={districtInfo.retry} />}
          {districts.error && <Failure message={districts.error.message} retry={districts.retry} />}
        </div>
        <div className={isExplore ? 'dashboard-scroll custom-scrollbar' : 'catalog-scroll'}>
          <div className="results-bar"><span role="status">{places.data ? t('dashboard.availableCount', { count: number.format(places.data.total) }) : t('search.destinationsGroup')}</span>
            <label><SlidersHorizontal size={14} /><select aria-label={t('dashboard.sortLabel')} value={sort} onChange={(event) => change({ sort: event.target.value, page: '', place: '' })}>
              <option value="featured">{t('dashboard.sortFeatured')}</option><option value="name">{t('dashboard.sortName')}</option>
              {(places.data?.has_ratings || sort === 'rating' && places.loading) && <option value="rating">{t('dashboard.sortRating')}</option>}
            </select></label>
          </div>
          {places.loading && <div className="skeleton-list" role="status" aria-label={t('dashboard.loadingDestinations')}><div /><div /><div /></div>}
          {places.error && <Failure message={t('dashboard.errorTitle')} retry={places.retry} />}
          {places.data && !places.data.items.length && <div className="message empty"><MapPin size={26} /><h3>{t('dashboard.emptyTitle')}</h3><p>{t('dashboard.emptyDesc')}</p>
            <button className="button secondary small" onClick={() => { setDraft(''); change({ q: '', category: '', page: '', place: '' }) }}>{t('dashboard.resetFilters')}</button></div>}
          <div className={isExplore ? 'place-list' : 'postcard-grid'}>{places.data?.items.map((place, index) => <PlaceCard key={place.id} place={place} index={index} active={active === place.slug}
            compact={isExplore} onSelect={isExplore && taluka && place.coordinates_verified ? () => change({ place: place.slug }) : undefined}
            onDetails={() => openPlace(place.slug)} />)}</div>
          {places.data && places.data.total_pages > 1 && <div className="pagination">
            <button className="icon-button" aria-label={t('dashboard.previousPage')} disabled={page === 1} onClick={() => change({ page: page - 1, place: '' })}><ChevronLeft size={19} /></button>
            <span>{t('dashboard.pageOf', { page, total: places.data.total_pages })}</span>
            <button className="icon-button" aria-label={t('dashboard.nextPage')} disabled={page >= places.data.total_pages} onClick={() => change({ page: page + 1, place: '' })}><ChevronRight size={19} /></button>
          </div>}
        </div>
      </section>

  return <main id="content" className="explore-page page-width">
    {showHero ? <EditorialHero region={region} category={category} openPlace={openPlace} />
      : isExplore && district && !taluka && districtRecord ? <DistrictHero key={districtRecord.slug} district={districtRecord} places={cinematicPlaces} onBack={() => chooseDistrict()} />
      : <section className="intro catalog-intro">
      <div><h1>{regional && !hidden ? regionName : title}</h1><p>{subtitle}</p></div>
      {!isExplore && <Link to={`/${browseParams}#explore-map`} className="button secondary"><MapPin size={17} />{t('editorial.browseMap')}</Link>}
    </section>}
    {(!district || !isExplore) && <RegionRibbon active={region} onChange={(next) => selectGeography({ region: next === 'all' ? '' : next, district: '', taluka: '' })} />}
    {isExplore && district && !taluka && <>
      {districtPlaces.error && <Failure message={districtPlaces.error.message} retry={districtPlaces.retry} />}
      {districtPlaces.loading && <div className="cinema-loading" role="status" aria-label={t('dashboard.loadingDestinations')} />}
      {!!cinematicPlaces.length && <DestinationCarousel key={resolvedDistrict} district={resolvedDistrict!} places={cinematicPlaces} selected={params.get('slide')}
        onSelect={(slug) => change({ slide: slug }, true)} onOpen={(slug) => change({ detail: slug, slide: slug })} />}
    </>}
    {showHero && <section className="editorial-section" id="discover" aria-labelledby="discover-heading">
      <div className="section-heading">
        <div><h2 id="discover-heading">{selectedCategory ? name(selectedCategory) : t('editorial.collection')}</h2><p>{regional ? subtitle : t('editorial.collectionIntro')}</p></div>
        <Link className="catalog-link" to={`/destinations${browseParams}`}>{t('editorial.viewAll')}<ArrowRight size={18} /></Link>
      </div>
      {categories.data && <div className="collection-filters" role="group" aria-label={t('editorial.refine')}>
        <button className="pill" aria-pressed={!category} onClick={() => chooseCategory('')}>{t('dashboard.allCategories')}</button>
        {categories.data.filter((item) => editorialCategories.has(item.slug)).map((item) => <button className="pill" key={item.slug}
          aria-pressed={category === item.slug} onClick={() => chooseCategory(item.slug)}><CategoryIcon slug={item.slug} size={14} />{name(item)}</button>)}
      </div>}
      {shelf.length ? <div className="postcard-grid">{shelf.map((place, index) => <PlaceCard key={place.id} place={place} index={index} onDetails={() => openPlace(place.slug)} />)}</div>
        : (picks.loading || places.loading) && <div className="skeleton-list postcard-grid" role="status" aria-label={t('dashboard.loadingDestinations')}><div /><div /><div /><div /></div>}
    </section>}
    {isExplore ? <section id="explore-map" className="editorial-section map-section" aria-label={t('editorial.findYourRegion')}>
      {showHero && <div className="section-heading">
        <div><h2>{t('editorial.findYourRegion')}</h2><p>{t('editorial.mapText')}</p></div>
        {coverage.data && <div className="coverage-strip" aria-label={t('ui.destinationCoverage')}>
          <span><Layers3 size={16} /><strong>{number.format(coverage.data.total_districts)}</strong> {t('ui.districts')}</span>
          <span><MapPin size={16} /><strong>{number.format(coverage.data.total_destinations)}</strong> {t('ui.places')}</span>
        </div>}
      </div>}
      <div className="explore-grid">
        <RegionMap state={state.data} stateStatus={state} districtMap={districtMap.data} districtStatus={districtMap}
          districtInfo={districtInfo.data} districts={districts.data ?? []} district={resolvedDistrict} taluka={taluka} regionDistricts={regionDistricts} places={markerPlaces} active={active}
          chooseDistrict={chooseDistrict}
          chooseTaluka={(slug) => selectGeography({ taluka: slug })} chooseMarker={selectMarker} />
        {results}
      </div>
    </section> : results}
    {showHero && districts.data && <DistrictDirectory districts={districtsInRegion(districts.data, region)} onEnter={chooseDistrict} />}
  </main>
}

import { useEffect, useLayoutEffect, useMemo, useRef, useState, type KeyboardEvent } from 'react'
import { geoMercator, geoPath, select, zoom, zoomIdentity, type ZoomBehavior } from 'd3'
import { useReducedMotion } from 'framer-motion'
import { ArrowLeft, ChevronRight, Compass, Expand, LocateFixed, MapPin, Minus, Plus, Shrink } from 'lucide-react'
import { useApp } from '../context/app'
import type { DestinationCard, DistrictDetail, DistrictSummary, DistrictTalukaGeoJsonResponse, MaharashtraGeoJsonResponse, Taluka } from '../types'
import { mapFeatures, type RegionFeature } from './geometry'

type Problem = { error?: Error; loading: boolean; retry: () => void }
type Props = {
  state?: MaharashtraGeoJsonResponse; districtMap?: DistrictTalukaGeoJsonResponse; districtInfo?: DistrictDetail;
  stateStatus: Problem; districtStatus: Problem; districts: DistrictSummary[]; district?: string; taluka?: string;
  regionDistricts?: string[];
  places: DestinationCard[]; active?: string; chooseDistrict: (slug?: string, origin?: Element | null) => void;
  chooseTaluka: (slug?: string) => void; chooseMarker: (slug: string) => void;
}

function activate(event: KeyboardEvent<SVGElement>, action: () => void) {
  if (event.key !== 'Enter' && event.key !== ' ') return
  event.preventDefault()
  action()
}

export function RegionMap({ state, districtMap, districtInfo, stateStatus, districtStatus, districts, district, taluka, regionDistricts, places, active, chooseDistrict, chooseTaluka, chooseMarker }: Props) {
  const { t, name, language } = useApp()
  const [size, setSize] = useState({ width: 800, height: 540 })
  const [hover, setHover] = useState<{ label: string; count?: number }>()
  const [full, setFull] = useState(false)
  const [fullscreenFallback, setFullscreenFallback] = useState(false)
  const [picker, setPicker] = useState('')
  const [finderOpen, setFinderOpen] = useState(false)
  const reduced = useReducedMotion()
  const panelRef = useRef<HTMLElement>(null)
  const fieldRef = useRef<HTMLDivElement>(null)
  const svgRef = useRef<SVGSVGElement>(null)
  const layerRef = useRef<SVGGElement>(null)
  const zoomRef = useRef<ZoomBehavior<SVGSVGElement, unknown> | null>(null)

  const stateLayer = useMemo(() => mapFeatures(state?.features), [state])
  const talukaLayer = useMemo(() => mapFeatures(districtMap?.features), [districtMap])
  const districtFeature = stateLayer.collection.features.find((feature) => feature.properties.slug === district)
  const talukaFeature = talukaLayer.collection.features.find((feature) => feature.properties.slug === taluka)
  const districtRecord = districtMap?.district ?? districtInfo ?? districts.find((item) => item.slug === district)
  const talukas: Taluka[] = districtMap?.talukas ?? districtInfo?.talukas ?? []
  const talukaRecord = talukas.find((item) => item.slug === taluka)
  const { width, height } = size
  const projection = useMemo(() => {
    const result = geoMercator()
    if (stateLayer.collection.features.length) {
      const insetX = width < 520 ? 12 : 55
      result.fitExtent([[insetX, 16], [width - insetX, height - 28]], stateLayer.collection)
    }
    return result
  }, [width, height, stateLayer])
  const path = useMemo(() => geoPath(projection), [projection])
  const regionalFeatures = useMemo(() => {
    if (!regionDistricts?.length) return undefined
    const features = stateLayer.collection.features.filter((feature) => regionDistricts.includes(String(feature.properties.slug)))
    return features.length ? { ...stateLayer.collection, features } : undefined
  }, [regionDistricts, stateLayer])
  const focus = talukaFeature ?? districtFeature ?? regionalFeatures
  const target = useMemo(() => {
    if (!focus) return zoomIdentity
    const [[x0, y0], [x1, y1]] = path.bounds(focus)
    const scale = Math.min(22, (width - 48) / (x1 - x0), (height - 55) / (y1 - y0))
    if (!Number.isFinite(scale)) return zoomIdentity
    return zoomIdentity.translate(width / 2, height / 2).scale(scale).translate(-(x0 + x1) / 2, -(y0 + y1) / 2)
  }, [focus, height, path, width])

  useLayoutEffect(() => {
    const field = fieldRef.current
    if (!field) return
    const sync = () => {
      const { width, height } = field.getBoundingClientRect()
      if (width > 100 && height > 100) setSize((current) => current.width === width && current.height === height ? current : { width, height })
    }
    sync()
    const observer = new ResizeObserver(sync)
    observer.observe(field)
    return () => observer.disconnect()
  }, [])

  useEffect(() => {
    const svg = svgRef.current
    const layer = layerRef.current
    if (!svg || !layer) return
    const behavior = zoom<SVGSVGElement, unknown>().scaleExtent([0.85, 45])
      .filter((event: Event & { button?: number; ctrlKey?: boolean }) => {
        if (event.type === 'wheel') return !!event.ctrlKey
        if (event.type === 'dblclick') return false
        if (event.type === 'touchstart') return true
        return !event.button
      })
      .on('zoom', ({ transform }) => select(layer).attr('transform', transform.toString()))
    zoomRef.current = behavior
    select(svg).call(behavior)
    return () => { select(svg).interrupt().on('.zoom', null) }
  }, [])

  function applyZoom(fit = target, factor?: number) {
    if (!svgRef.current || !zoomRef.current) return
    const svg = select(svgRef.current).interrupt()
    const behavior = zoomRef.current
    if (reduced) {
      if (factor) svg.call(behavior.scaleBy, factor)
      else svg.call(behavior.transform, fit)
    } else {
      const transition = svg.transition().duration(factor ? 210 : 440)
      if (factor) transition.call(behavior.scaleBy, factor)
      else transition.call(behavior.transform, fit)
    }
  }

  useEffect(() => {
    const svg = svgRef.current
    const behavior = zoomRef.current
    if (!svg || !behavior) return
    const selection = select(svg).interrupt()
    if (reduced) selection.call(behavior.transform, target)
    else selection.transition().duration(440).call(behavior.transform, target)
  }, [target, reduced])

  useEffect(() => {
    const update = () => setFull(document.fullscreenElement === panelRef.current)
    document.addEventListener('fullscreenchange', update)
    return () => document.removeEventListener('fullscreenchange', update)
  }, [])

  useEffect(() => {
    if (!fullscreenFallback) return
    const exit = (event: globalThis.KeyboardEvent) => { if (event.key === 'Escape') setFullscreenFallback(false) }
    document.addEventListener('keydown', exit)
    return () => document.removeEventListener('keydown', exit)
  }, [fullscreenFallback])

  async function toggleFullscreen() {
    if (fullscreenFallback) setFullscreenFallback(false)
    else if (full) await document.exitFullscreen()
    else {
      try { await panelRef.current!.requestFullscreen() } catch { setFullscreenFallback(true) }
    }
  }

  function featureName(feature: RegionFeature) {
    return String((language === 'mr' && feature.properties.name_mr) || feature.properties.name_en || feature.properties.slug)
  }

  const visibleTalukas = districtMap?.available ? talukaLayer.collection.features : []
  const mapError = stateStatus.error || stateLayer.invalid || (state && !stateLayer.collection.features.length)
  const talukaError = districtStatus.error || talukaLayer.invalid
  const missingBoundary = districtMap && (!districtMap.available || (talukaRecord && !talukaFeature))
  const districtLabel = districtRecord ? name(districtRecord) : district
  const talukaLabel = talukaRecord ? name(talukaRecord) : taluka
  const filtered = districts.filter((item) => `${item.name_en} ${item.name_mr} ${item.aliases.join(' ')}`.toLowerCase().includes(picker.trim().toLowerCase()))

  function pickDistrict(slug?: string, origin?: Element | null) {
    setHover(undefined)
    setFinderOpen(false)
    setPicker('')
    chooseDistrict(slug, origin)
  }

  function pickTaluka(slug?: string) {
    setHover(undefined)
    chooseTaluka(slug)
  }

  function renderBoundary(feature: RegionFeature, index: number, isTaluka: boolean) {
    const slug = String(feature.properties.slug)
    const label = featureName(feature)
    const selected = isTaluka ? taluka === slug : district === slug
    const enabled = isTaluka || !district
    const outsideRegion = !isTaluka && !district && !!regionDistricts && !regionDistricts.includes(slug)
    const count = feature.properties.destination_count as number | undefined
    const onChoose = (origin?: Element | null) => isTaluka ? pickTaluka(slug) : pickDistrict(slug, origin)
    return <path key={slug} d={path(feature) ?? ''} data-region={slug}
      className={`boundary shade-${(index * 7 + Math.floor(index / 3)) % 6}${selected ? ' selected' : ''}${enabled ? ' actionable' : ' subdued'}${isTaluka ? ' taluka-boundary' : ''}${outsideRegion ? ' outside-region' : ''}`}
      role={enabled ? 'button' : undefined} tabIndex={enabled ? 0 : undefined} aria-hidden={!enabled || undefined}
      aria-label={enabled ? label : undefined} aria-pressed={enabled ? selected : undefined}
      onClick={enabled ? (event) => onChoose(event.currentTarget) : undefined} onKeyDown={enabled ? (event) => activate(event, () => onChoose(event.currentTarget)) : undefined}
      onPointerEnter={enabled ? () => setHover({ label, count }) : undefined} onPointerLeave={() => setHover(undefined)}
      onFocus={enabled ? () => setHover({ label, count }) : undefined} onBlur={() => setHover(undefined)}>
      {enabled && <title>{label}{count === undefined ? '' : ` · ${t('map.destinationsCount', { count })}`}</title>}
    </path>
  }

  const labels = district ? visibleTalukas : stateLayer.collection.features
  const labelScale = focus ? target.k : 1

  return <section className={`map-panel surface${fullscreenFallback ? ' map-fullscreen' : ''}`} ref={panelRef} aria-label={t('ui.interactiveMap')}>
    <div className="map-toolbar">
      <nav className="breadcrumbs" aria-label={t('ui.breadcrumbs')}>
        {district ? <><button className="icon-button map-back" aria-label={t(taluka ? 'map.backToDistrict' : 'map.backToState')}
          onClick={() => taluka ? pickTaluka() : pickDistrict()}><ArrowLeft size={17} /></button>
          <button onClick={() => pickDistrict()}>{t('map.maharashtra')}</button></> : <strong><MapPin size={16} />{t('map.maharashtra')}</strong>}
        {district && <><ChevronRight size={13} />{taluka ? <button onClick={() => pickTaluka()}>{districtLabel}</button> : <strong aria-current="page">{districtLabel}</strong>}</>}
        {taluka && <><ChevronRight size={13} /><strong aria-current="page">{talukaLabel}</strong></>}
      </nav>
      <div className="region-controls">
        {district && <select className="region-select" aria-label={t('map.talukaSelectorLabel')} value={taluka ?? ''} onChange={(event) => pickTaluka(event.target.value || undefined)}>
          <option value="">{t('map.allTalukas')}</option>
          {talukas.map((item) => <option key={item.id} value={item.slug}>{name(item)} · {item.destination_count}</option>)}
          {taluka && !talukaRecord && <option value={taluka}>{taluka}</option>}
        </select>}
        <div className="region-finder" onBlur={(event) => { if (!event.currentTarget.contains(event.relatedTarget)) setFinderOpen(false) }}>
          <button className="button small secondary" aria-expanded={finderOpen} onClick={() => setFinderOpen((open) => !open)}><MapPin size={15} />{t('map.districtSelectorLabel')}</button>
          {finderOpen && <div className="region-popover surface" onKeyDown={(event) => { if (event.key === 'Escape') { setFinderOpen(false); event.currentTarget.previousElementSibling instanceof HTMLElement && event.currentTarget.previousElementSibling.focus() } }}>
            <input autoFocus aria-label={t('ui.findDistrict')} placeholder={t('ui.findDistrict')} value={picker} onChange={(event) => setPicker(event.target.value)} />
            <ul>{filtered.map((item) => <li key={item.id}><button onClick={(event) => pickDistrict(item.slug, event.currentTarget)}>{name(item)}<span>{item.destination_count}</span></button></li>)}</ul>
            {!filtered.length && <p>{t('search.noResults')}</p>}
          </div>}
        </div>
      </div>
    </div>
    <div className="map-field" ref={fieldRef}>
      <div className="map-compass" aria-hidden="true"><span>N</span><Compass size={31} strokeWidth={1.25} /></div>
      {!district && <span className="sea-label" aria-hidden="true">{t('ui.arabianSea')}</span>}
      <svg ref={svgRef} className="regional-svg" viewBox={`0 0 ${width} ${height}`} aria-label={t('ui.interactiveMap')}>
        <g ref={layerRef}>
          {stateLayer.collection.features.map((feature, index) => renderBoundary(feature, index, false))}
          {visibleTalukas.map((feature, index) => renderBoundary(feature, index, true))}
          {labels.map((feature) => {
            const [x, y] = path.centroid(feature)
            if (!Number.isFinite(x) || !Number.isFinite(y)) return null
            const slug = String(feature.properties.slug)
            const long = featureName(feature)
            const coastal = !district && (slug === 'mumbai-city' || slug === 'mumbai-suburban')
            const fontSize = (width < 520 ? 8 : 10.5) / labelScale
            const labelX = coastal ? Math.max(6, x - (width < 520 ? 14 : 32)) : x
            const labelY = coastal ? y + (slug === 'mumbai-city' ? fontSize * 1.2 : -fontSize * 1.1) : y
            const text = !coastal && long.length > 20 && long.includes(' ') ? long.split(/ (.*)/, 2) : [long]
            return <g key={slug} className="map-label-group" aria-hidden="true">
              {coastal && <path d={`M${x},${y} L${labelX + 3},${labelY}`} fill="none" stroke="var(--teal)" strokeWidth={0.8 / labelScale} />}
              <text className={`boundary-label${taluka && slug !== taluka ? ' muted-label' : ''}`} x={labelX} y={labelY}
                style={coastal ? { textAnchor: 'end' } : undefined} fontSize={fontSize} strokeWidth={2.6 / labelScale}>
                {text.map((line, index) => <tspan key={line} x={labelX} dy={index ? '1.12em' : text.length > 1 ? '-.54em' : '0'}>{line}</tspan>)}
              </text>
            </g>
          })}
          {taluka && places.filter((place) => place.coordinates_verified).map((place) => {
            const pixel = projection([place.longitude, place.latitude])
            if (!pixel) return null
            const selected = active === place.slug
            return <g key={place.id} transform={`translate(${pixel.join(',')}) scale(${1 / target.k})`} className={`map-marker${selected ? ' selected' : ''}`}
              data-marker={place.slug} tabIndex={0} role="button" aria-label={name(place)} aria-pressed={selected}
              onClick={() => chooseMarker(place.slug)} onKeyDown={(event) => activate(event, () => chooseMarker(place.slug))}
              onPointerEnter={() => setHover({ label: name(place) })} onPointerLeave={() => setHover(undefined)}
              onFocus={() => setHover({ label: name(place) })} onBlur={() => setHover(undefined)}>
              <title>{name(place)}</title><circle r="15" fill="transparent" />
              {selected && <circle className="marker-pulse-ring" r="11" />}
              <circle className="marker-dot" r={selected ? 7 : 5.5} />
            </g>
          })}
        </g>
      </svg>
      {hover && <div className="map-tooltip" role="status"><strong>{hover.label}</strong>{hover.count !== undefined && <span>{t('map.destinationsCount', { count: hover.count })}</span>}</div>}
      {(stateStatus.loading || districtStatus.loading || mapError || talukaError || missingBoundary) && <div className="map-notice" role="status">
        {mapError || talukaError ? <>{t('map.mapError')} <button onClick={mapError ? stateStatus.retry : districtStatus.retry}>{t('map.retry')}</button></>
          : stateStatus.loading ? t('map.loadingState') : districtStatus.loading ? t('map.loadingDistrict')
            : <><strong>{t('map.missingTalukaBoundaryTitle')}</strong><br />{t('map.missingTalukaBoundaryDesc')}</>}
      </div>}
      <div className="zoom-controls">
        <button className="icon-button" title={t('map.zoomIn')} aria-label={t('map.zoomIn')} onClick={() => applyZoom(target, 1.35)}><Plus size={19} /></button>
        <button className="icon-button" title={t('map.zoomOut')} aria-label={t('map.zoomOut')} onClick={() => applyZoom(target, 1 / 1.35)}><Minus size={19} /></button>
        <button className="icon-button" title={t('map.resetView')} aria-label={t('map.resetView')} onClick={() => applyZoom()}><LocateFixed size={18} /></button>
        <button className="icon-button" title={t(full || fullscreenFallback ? 'map.exitFullscreen' : 'map.fullscreen')} aria-label={t(full || fullscreenFallback ? 'map.exitFullscreen' : 'map.fullscreen')} onClick={() => void toggleFullscreen()}>{full || fullscreenFallback ? <Shrink size={17} /> : <Expand size={17} />}</button>
      </div>
      <div className="map-legend"><span />{t(taluka ? 'ui.destinationPin' : district ? 'ui.talukaBoundary' : 'ui.districtBoundary')}</div>
    </div>
    <footer className="map-footer"><span><Compass size={14} />{t('ui.mapHint')}</span><a href="https://github.com/datta07/INDIAN-SHAPEFILES" target="_blank" rel="noreferrer">{t('ui.boundaryCredit')}</a></footer>
  </section>
}

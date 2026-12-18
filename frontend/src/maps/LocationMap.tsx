import { useEffect, useRef, useState } from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { useApp } from '../context/app'

export default function LocationMap({ latitude, longitude, title }: { latitude: number; longitude: number; title: string }) {
  const { t } = useApp()
  const node = useRef<HTMLDivElement>(null)
  const [unavailable, setUnavailable] = useState(false)
  useEffect(() => {
    const container = node.current!
    const point: L.LatLngExpression = [latitude, longitude]
    const map = L.map(container, { scrollWheelZoom: false, zoomAnimation: false }).setView(point, 13)
    const marker = L.circleMarker(point, { radius: 9, weight: 3, color: '#ffffff', fillColor: '#b2522b', fillOpacity: 1 }).addTo(map)
    const label = document.createElement('span')
    label.textContent = title
    marker.bindTooltip(label, { direction: 'top' })
    const tileUrl = import.meta.env.VITE_TILE_URL || 'https://tile.openstreetmap.org/{z}/{x}/{y}.png'
    const attribution = import.meta.env.VITE_TILE_ATTRIBUTION || '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
    const layer = L.tileLayer(tileUrl, { maxZoom: 19, attribution }).addTo(map)
    layer.on('tileerror', () => setUnavailable(true))
    layer.on('loading', () => setUnavailable(false))
    const observer = new ResizeObserver(() => map.invalidateSize())
    observer.observe(container)
    return () => { observer.disconnect(); map.remove() }
  }, [latitude, longitude, title])

  return <div>
    <div ref={node} className="leaflet-location" aria-label={title} />
    {unavailable && <p className="muted" role="status">{t('ui.tilesUnavailable')}</p>}
    <a className="text-link" href="https://www.openstreetmap.org/fixthemap" target="_blank" rel="noreferrer">{t('ui.reportIssue')}</a>
  </div>
}

import type { Feature, FeatureCollection, MultiPolygon, Polygon, Position } from 'geojson'
import type { GeoJsonFeature } from '../types'

export type RegionFeature = Feature<Polygon | MultiPolygon, Record<string, unknown>>

function signedArea(ring: Position[]) {
  return ring.slice(1).reduce((sum, point, index) => sum + ring[index][0] * point[1] - point[0] * ring[index][1], 0)
}

function rewind(polygon: Position[][]) {
  if (!polygon.length) throw new Error('Polygon is empty')
  return polygon.map((ring, index) => {
    if (ring.length < 4 || ring.some(([x, y]) => !Number.isFinite(x) || !Number.isFinite(y) || x < 72 || x > 82 || y < 15 || y > 23)) {
      throw new Error('Invalid Maharashtra ring')
    }
    // D3's spherical projection expects clockwise exteriors for small polygons.
    return (signedArea(ring) > 0) === (index === 0) ? [...ring].reverse() : ring
  })
}

export function mapFeatures(source?: GeoJsonFeature[]): { collection: FeatureCollection<Polygon | MultiPolygon, Record<string, unknown>>; invalid: boolean } {
  const features: RegionFeature[] = []
  let invalid = false
  for (const feature of source ?? []) {
    try {
      const { type, coordinates } = feature.geometry
      const geometry: Polygon | MultiPolygon = type === 'Polygon'
        ? { type, coordinates: rewind(coordinates as Position[][]) }
        : { type, coordinates: (coordinates as Position[][][]).map(rewind) }
      if (!feature.properties.slug || geometry.coordinates.length === 0) throw new Error('Missing map feature')
      features.push({ ...feature, geometry })
    } catch {
      invalid = true
    }
  }
  return { collection: { type: 'FeatureCollection', features }, invalid }
}

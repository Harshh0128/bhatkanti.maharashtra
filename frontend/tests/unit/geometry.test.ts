import { geoMercator, geoPath } from 'd3'
import { describe, expect, test } from 'vitest'
import { mapFeatures } from '../../src/maps/geometry'
import type { GeoJsonFeature } from '../../src/types'

const ring = [[73, 18], [74, 18], [74, 19], [73, 19], [73, 18]]
const polygon: GeoJsonFeature = { type: 'Feature', properties: { slug: 'region' }, geometry: { type: 'Polygon', coordinates: [ring] } }

describe('map geometry', () => {
  test('normalizes right-hand-rule polygons for D3 without modifying input', () => {
    const { collection, invalid } = mapFeatures([polygon])
    expect(invalid).toBe(false)
    expect(collection.features[0].geometry.coordinates[0]).toEqual([...ring].reverse())
    expect(polygon.geometry.coordinates).toEqual([ring])
    const bounds = geoPath(geoMercator().scale(100)).bounds(collection)
    expect(bounds[1][0] - bounds[0][0]).toBeLessThan(2)
  })

  test('omits broken geometry and reports the failure', () => {
    const invalidFeature = { ...polygon, geometry: { ...polygon.geometry, coordinates: [[[12, 46], ...ring]] } }
    const result = mapFeatures([invalidFeature, polygon])
    expect(result.invalid).toBe(true)
    expect(result.collection.features).toHaveLength(1)
  })
})

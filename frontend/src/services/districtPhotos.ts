import { destinationPhoto, districtCovers } from './photos'
import type { DestinationCard, DistrictSummary } from '../types'

// Covers are reviewed local landmarks with source credits in the photo manifest.
export { districtCovers } from './photos'

export function districtPhoto(district: Pick<DistrictSummary, 'slug' | 'image_url'>, places: DestinationCard[] = []) {
  const curated = destinationPhoto(districtCovers[district.slug])
  if (curated) return curated
  const place = places.find((item) => item.district.slug === district.slug && (destinationPhoto(item.slug) || item.image_url))
  if (place) return destinationPhoto(place.slug) ?? { url: place.image_url!, author: place.image_attribution ?? '', license: place.image_license ?? '', source: undefined }
  return district.image_url ? { url: district.image_url, author: '', license: '', source: undefined } : undefined
}

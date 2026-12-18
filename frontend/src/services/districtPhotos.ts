import { destinationPhoto } from './photos'
import type { DestinationCard, DistrictSummary } from '../types'

// Every cover is a real destination in this district. No regional stock-photo fallback.
export const districtCovers: Record<string, string> = {
  pune: 'rajgad-fort', satara: 'kaas-plateau', sindhudurg: 'tarkarli-beach',
  'chhatrapati-sambhajinagar': 'ellora-caves', chandrapur: 'tadoba-andhari-tiger-reserve',
  nandurbar: 'toranmal', nashik: 'harihar-fort', 'mumbai-suburban': 'global-vipassana-pagoda',
  nagpur: 'ambazari-lake', latur: 'siddheshwar-and-ratneshwar-temple-latur',
}

export function districtPhoto(district: Pick<DistrictSummary, 'slug' | 'image_url'>, places: DestinationCard[] = []) {
  const curated = destinationPhoto(districtCovers[district.slug])
  if (curated) return curated
  const place = places.find((item) => item.district.slug === district.slug && (destinationPhoto(item.slug) || item.image_url))
  if (place) return destinationPhoto(place.slug) ?? { url: place.image_url!, author: place.image_attribution ?? '', license: place.image_license ?? '', source: undefined }
  return district.image_url ? { url: district.image_url, author: '', license: '', source: undefined } : undefined
}

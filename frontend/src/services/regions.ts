import { api } from './api'
import type { DestinationCard, DestinationListResponse, DistrictSummary } from '../types'

export const regions = ['all', 'sahyadri', 'konkan', 'western', 'marathwada', 'vidarbha', 'khandesh'] as const
export type Region = typeof regions[number]

const sahyadriDistricts = new Set(['pune', 'satara', 'kolhapur', 'nashik', 'thane', 'palghar', 'raigad', 'ratnagiri', 'sindhudurg'])
const khandeshDistricts = new Set(['dhule', 'jalgaon', 'nandurbar'])
const divisions = {
  konkan: ['Konkan'], western: ['Pune'], marathwada: ['Chhatrapati Sambhajinagar'], vidarbha: ['Nagpur', 'Amravati'],
}

export function parseRegion(value: string | null): Region {
  return regions.find((region) => region === value) ?? 'all'
}

export function districtsInRegion(districts: DistrictSummary[], region: Region) {
  if (region === 'all') return districts
  if (region === 'sahyadri') return districts.filter(({ slug }) => sahyadriDistricts.has(slug))
  if (region === 'khandesh') return districts.filter(({ slug }) => khandeshDistricts.has(slug))
  return districts.filter(({ division }) => divisions[region].some((member) => member === division))
}

export async function loadEditorialPicks(slugs: string, signal: AbortSignal) {
  const results = await Promise.allSettled(slugs.split(',').map((slug) => api<DestinationCard>(`/destinations/${encodeURIComponent(slug)}`, { signal })))
  const places = results.flatMap((result) => result.status === 'fulfilled' ? [result.value] : [])
  if (!places.length && results[0]?.status === 'rejected') throw results[0].reason
  return places
}

export async function loadRegionalDestinations(search: string, signal: AbortSignal): Promise<DestinationListResponse> {
  const filters = new URLSearchParams(search)
  const members = filters.getAll('member')
  filters.delete('member')
  const page = Number(filters.get('page')) || 1
  const pageSize = Number(filters.get('page_size')) || 12
  const sort = filters.get('sort')
  filters.set('page_size', '100')

  const districtResults = await Promise.all(members.map(async (district) => {
    const districtQuery = new URLSearchParams(filters)
    districtQuery.set('district', district)
    districtQuery.set('page', '1')
    const load = () => api<DestinationListResponse>(`/destinations?${districtQuery}`, { signal })
    const first = await load()
    const items = [...first.items]
    for (let next = 2; next <= first.total_pages; next += 1) {
      districtQuery.set('page', String(next))
      items.push(...(await load()).items)
    }
    return { items, has_ratings: first.has_ratings }
  }))

  const items = districtResults.flatMap((result) => result.items)
  const compareNames = new Intl.Collator('en').compare
  items.sort((a, b) => {
    const byName = compareNames(a.name_en, b.name_en) || a.id - b.id
    if (sort === 'name') return byName
    const byFeatured = Number(b.is_featured) - Number(a.is_featured) || byName
    if (sort !== 'rating') return byFeatured
    return (b.average_rating ?? 0) - (a.average_rating ?? 0) || b.review_count - a.review_count || byFeatured
  })
  return {
    items: items.slice((page - 1) * pageSize, page * pageSize), total: items.length, page, page_size: pageSize,
    total_pages: Math.max(1, Math.ceil(items.length / pageSize)), has_ratings: districtResults.some((result) => result.has_ratings),
  }
}

import { api } from './api'
import { destinationPhoto } from './photos'
import type { DestinationListResponse } from '../types'

export async function loadDistrictPlaces(path: string, signal: AbortSignal) {
  const first = await api<DestinationListResponse>(path, { signal })
  const places = [...first.items]
  for (let page = 2; page <= first.total_pages; page += 1) {
    const url = new URL(path, 'http://localhost')
    url.searchParams.set('page', String(page))
    places.push(...(await api<DestinationListResponse>(`${url.pathname}${url.search}`, { signal })).items)
  }
  // Keep the API's order within each group, placing available photographs first.
  return places.sort((a, b) => Number(!!(destinationPhoto(b.slug) || b.image_url)) - Number(!!(destinationPhoto(a.slug) || a.image_url)))
}

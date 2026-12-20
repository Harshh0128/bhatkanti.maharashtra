import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, test } from 'vitest'
import { Photo } from '../../src/components/PlaceCard'
import { districtPhoto } from '../../src/services/districtPhotos'
import { destinationPhoto, districtCovers } from '../../src/services/photos'
import destinations from '../../../data/destinations/maharashtra_destinations.json'

afterEach(cleanup)

describe('photo coverage', () => {
  test('every dataset district resolves to a bundled, attributed photograph', () => {
    const districts = new Set(destinations.map((place) => place.district_slug))
    expect(districts.size).toBe(36)
    expect(Object.keys(districtCovers).sort()).toEqual([...districts].sort())
    for (const slug of districts) {
      const photo = districtPhoto({ slug })
      expect(photo?.url).toMatch(/^\/photos\//)
      expect(photo?.source).toMatch(/^https:\/\//)
      expect(photo?.author).toBeTruthy()
    }
  })

  test('every temple has an exact photo or an attributed district reference', () => {
    const temples = destinations.filter((place) => place.category_slug === 'temples')
    expect(temples).toHaveLength(56)
    for (const place of temples) {
      const photo = destinationPhoto(place.slug) ?? districtPhoto({ slug: place.district_slug })
      expect(photo?.url).toMatch(/^\/photos\//)
      expect(photo?.source).toMatch(/^https:\/\//)
    }
  })
})

describe('photo loading', () => {
  const fallback = { url: '/photos/rajgad-fort.jpg', label: 'District view · Pune' }

  test('shows a labelled district view when the destination image fails', () => {
    render(<Photo url="https://example.com/temple.jpg" alt="Temple" category="temples" fallback={fallback} />)
    fireEvent.error(screen.getByRole('img', { name: 'Temple' }))
    expect(screen.getByRole('img', { name: fallback.label }).getAttribute('src')).toContain(fallback.url)
    expect(screen.getByText(fallback.label)).toBeTruthy()
  })

  test('labels a district reference when no destination photo exists', () => {
    render(<Photo alt="Temple" category="temples" fallback={fallback} />)
    expect(screen.getByRole('img', { name: fallback.label })).toBeTruthy()
    expect(screen.getByText(fallback.label)).toBeTruthy()
  })

  test('a failed fallback never loops or shows an unavailable message, and a new image can load', () => {
    const view = render(<Photo alt="Temple" category="temples" fallback={fallback} />)
    fireEvent.error(screen.getByRole('img', { name: fallback.label }))
    expect(view.container.querySelector('img')).toBeNull()
    expect(view.container.textContent).not.toMatch(/unavailable|no photo/i)
    view.rerender(<Photo url="/photos/bhimashankar-temple.jpg" alt="Bhimashankar" category="temples" fallback={fallback} />)
    expect(screen.getByRole('img', { name: 'Bhimashankar' }).getAttribute('src')).toContain('/photos/bhimashankar-temple.jpg')
  })
})

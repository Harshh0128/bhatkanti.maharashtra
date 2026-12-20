import references from '../data/photoReferences.json'

export interface PhotoReference {
  file: string;
  subject: string;
  author: string;
  license: string;
  source: string;
  url: string;
  download_url?: string;
  district?: string;
}

const photos: Record<string, PhotoReference> = references.photos

export function destinationPhoto(slug: string): PhotoReference | undefined {
  return photos[slug]
}

export const photoSlugs = Object.keys(photos)
export const districtCovers: Record<string, string> = references.districts

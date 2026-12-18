const photos: Record<string, { file: string; author: string; license: string }> = {
  'rajgad-fort': { file: 'Rajgad_after_monsoon.jpg', author: 'Goldengoof', license: 'Public domain' },
  'torna-fort': { file: 'Way_to_Rajgad_from_Torna.jpg', author: 'Sopan Patil', license: 'CC BY-SA 4.0' },
  'tarkarli-beach': { file: 'Beautiful_beach_of_india.jpg', author: 'Siddhesh ganesh parab', license: 'CC0 1.0' },
  'kaas-plateau': { file: 'Kaas-7016.jpg', author: 'Parabsachin', license: 'CC BY-SA 4.0' },
  'ellora-caves': { file: 'Kailasa_Temple,_Ellora,_Aurangabad,_Maharashtra,_India_(2012).jpg', author: 'PRAYAS2690', license: 'CC BY-SA 4.0' },
  'tadoba-andhari-tiger-reserve': { file: 'Roma_tigress_on_a_morning_greeted_by_tourist.jpg', author: 'DaduTonge', license: 'CC0 1.0' },
  toranmal: { file: 'Toranmal_hill_station.jpg', author: 'Er.aksharma17', license: 'CC BY-SA 4.0' },
  'harihar-fort': { file: 'Hariharfort.jpg', author: 'Ccmarathe', license: 'CC BY-SA 4.0' },
  'bhimashankar-temple': { file: 'Bhimashankar.jpg', author: 'SaurabhJain', license: 'Public domain' },
  'vasota-fort': { file: 'Vasota.jpg', author: 'Ccmarathe', license: 'CC BY-SA 4.0' },
  'mulshi-dam': { file: 'Mulashi-2.JPG', author: 'Vishalsdhumal', license: 'Public domain' },
  'global-vipassana-pagoda': { file: 'GlobalVipasanaPagoda.JPG', author: 'Pradeep717', license: 'CC BY-SA 3.0' },
  'bandra-fort': { file: 'Bandra-fort-mumbai.jpg', author: 'Asheshshah', license: 'CC BY-SA 4.0' },
  'ambazari-lake': { file: 'AmbazariLake.JPG', author: 'Wiknowme', license: 'CC BY-SA 3.0' },
  'siddheshwar-and-ratneshwar-temple-latur': { file: 'Satyamjaite.jpg', author: 'Guruduttdeshpande', license: 'Public domain' },
}

export function destinationPhoto(slug: string) {
  const photo = photos[slug]
  if (!photo) return undefined
  return {
    ...photo,
    url: `/photos/${slug}.jpg`,
    source: `https://commons.wikimedia.org/wiki/File:${encodeURIComponent(photo.file)}`,
  }
}

export const photoSlugs = Object.keys(photos)

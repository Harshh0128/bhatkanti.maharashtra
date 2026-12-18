import { useState } from 'react'
import { ArrowUpRight, Search } from 'lucide-react'
import { useApp } from '../../context/app'
import { districtPhoto } from '../../services/districtPhotos'
import type { DistrictSummary } from '../../types'
import { Photo } from '../PlaceCard'
import { ScrollReveal } from './ScrollReveal'

export function DistrictDirectory({ districts, onEnter }: { districts: DistrictSummary[]; onEnter: (slug: string, source: Element) => void }) {
  const { t, name } = useApp()
  const [search, setSearch] = useState('')
  const items = districts.filter((district) => `${district.name_en} ${district.name_mr} ${district.aliases.join(' ')}`.toLocaleLowerCase().includes(search.trim().toLocaleLowerCase()))
  return <section className="editorial-section district-directory" id="districts" aria-labelledby="districts-heading">
    <ScrollReveal><div className="section-heading"><div><span className="eyebrow">{t('cinema.browseDistricts')}</span>
      <h2 id="districts-heading">{t('cinema.districts')}</h2><p>{t('cinema.districtsIntro')}</p></div>
      <label className="search-field"><Search size={17} /><input value={search} onChange={(event) => setSearch(event.target.value)}
        placeholder={t('cinema.districtSearch')} aria-label={t('cinema.districtSearch')} /></label></div></ScrollReveal>
    <div className="district-card-grid">{items.map((district, index) => <ScrollReveal key={district.slug} delay={index % 4 * 0.08}>
      <button className="district-card" data-district-card={district.slug} onClick={(event) => onEnter(district.slug, event.currentTarget)} aria-label={`${t('cinema.enter')} · ${name(district)}`}>
        <Photo url={districtPhoto(district)?.url} alt={name(district)} category="nature" />
        <span className="district-card-shade" /><span className="district-card-count technical">{t('cinema.locations', { count: district.destination_count })}</span>
        <span className="district-card-copy"><span className="district-card-name">{name(district)}</span>
          <span className="district-card-cta">{t('cinema.enter')}<ArrowUpRight size={19} /></span></span>
      </button>
    </ScrollReveal>)}</div>
    {!items.length && <p className="message" role="status">{t('search.noResults')}</p>}
  </section>
}

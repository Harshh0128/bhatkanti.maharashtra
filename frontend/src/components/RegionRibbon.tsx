import { Compass } from 'lucide-react'
import { useApp } from '../context/app'
import { regions, type Region } from '../services/regions'

export function RegionRibbon({ active, onChange }: { active: Region; onChange: (region: Region) => void }) {
  const { t } = useApp()
  return <section className="region-ribbon" aria-label={t('editorial.browseRegion')}>
    <span className="ribbon-label"><Compass size={16} />{t('editorial.browseRegion')}</span>
    <div className="ribbon-options custom-scrollbar">
      {regions.map((region) => <button className="pill region-pill" key={region} aria-pressed={region === active} onClick={() => onChange(region)}>
        {t(`editorial.regions.${region}.name`)}
      </button>)}
    </div>
  </section>
}

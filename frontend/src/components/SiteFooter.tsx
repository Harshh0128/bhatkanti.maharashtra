import { Compass, ExternalLink } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useApp } from '../context/app'
import { destinationPhoto, photoSlugs } from '../services/photos'

export function SiteFooter() {
  const { t } = useApp()
  return <footer className="site-footer"><div className="page-width footer-inner">
    <div className="footer-identity">
      <Link className="brand footer-brand" to="/"><span className="brand-icon"><Compass size={23} strokeWidth={1.65} /></span><span lang="mr">{t('appName')}</span></Link>
      <p>{t('editorial.tagline')}</p>
    </div>
    <nav className="footer-nav" aria-label={t('nav.explore')}>
      <Link to="/#explore-map">{t('editorial.browseMap')}</Link><Link to="/destinations">{t('nav.destinations')}</Link>
      <Link to="/hidden-gems">{t('nav.hiddenGems')}</Link><Link to="/trips">{t('nav.myTrips')}</Link>
    </nav>
    <div className="footer-sources">
      <a href={`${(import.meta.env.VITE_API_BASE_URL || '/api').replace(/\/$/, '')}/coverage`} target="_blank" rel="noreferrer">{t('editorial.coverage')} <ExternalLink size={13} /></a>
      <details><summary>{t('editorial.photoCredits')}</summary>
        <ul>{photoSlugs.map((slug) => {
          const photo = destinationPhoto(slug)!
          return <li key={slug}><a href={photo.source} target="_blank" rel="noreferrer">{photo.file.replaceAll('_', ' ').replace(/\.jpe?g$/i, '')} · {photo.author} · {photo.license}</a></li>
        })}</ul>
      </details>
    </div>
  </div></footer>
}

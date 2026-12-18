import { Heart } from 'lucide-react'
import { useSearchParams } from 'react-router-dom'
import { useApp } from '../context/app'
import { PlaceCard } from '../components/PlaceCard'
import { Failure, Loading } from '../components/common'

export default function Favourites() {
  const { t, favourites, user, checkingUser, favouritesLoading, favouriteError, refreshFavourites } = useApp()
  const [params, setParams] = useSearchParams()
  return <main id="content" className="page-width secondary-page">
    <div className="secondary-heading"><Heart size={25} /><h1>{t('favourites.title')}</h1></div>
    <p className="muted">{t(user ? 'favourites.subtitleAuth' : 'favourites.subtitleGuest')}</p>
    {(checkingUser || favouritesLoading) ? <Loading /> : favouriteError ? <Failure message={favouriteError} retry={refreshFavourites} />
      : favourites.length ? <div className="favourite-grid">{favourites.map((place) => <PlaceCard key={place.id} place={place} onDetails={() => {
        const next = new URLSearchParams(params)
        next.set('detail', place.slug)
        setParams(next)
      }} />)}</div> : <div className="surface message empty"><Heart size={27} /><p>{t('favourites.empty')}</p></div>}
  </main>
}

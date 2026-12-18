import { lazy, StrictMode, Suspense, useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Link, NavLink, Route, Routes, useLocation, useSearchParams } from 'react-router-dom'
import { Compass, Globe2, Heart, Menu, Moon, Sun, UserRound, X } from 'lucide-react'
import { AnimatePresence, MotionConfig } from 'framer-motion'
import { AppProvider, useApp } from './context/app'
import { GlobalSearch } from './components/Search'
import { Loading } from './components/common'
import { SiteFooter } from './components/SiteFooter'
import { DistrictTransition } from './components/cinema/DistrictTransition'
import { DestinationDetails } from './components/DestinationDetails'
import Explore from './pages/Explore'
import './index.css'
import './editorial.css'
import './cinema.css'

const Account = lazy(() => import('./pages/Account'))
const Favourites = lazy(() => import('./pages/Favourites'))
const Trips = lazy(() => import('./pages/Trips'))
const Admin = lazy(() => import('./pages/Admin'))

function Header() {
  const { t, language, setLanguage, theme, toggleTheme, user } = useApp()
  const [menu, setMenu] = useState(false)
  const { pathname, search } = useLocation()
  const explore = pathname === '/' || pathname === '/destinations' || pathname === '/hidden-gems'
  const links = [
    ['/', 'nav.explore'], ['/destinations', 'nav.destinations'], ['/hidden-gems', 'nav.hiddenGems'], ['/trips', 'nav.myTrips'],
    ...(user?.role === 'admin' ? [['/admin', 'nav.admin']] : []),
  ]
  return <header className="site-header"><div className="page-width header-inner">
    <Link to="/" className="brand" onClick={() => setMenu(false)}><span className="brand-icon"><Compass size={24} strokeWidth={1.65} /></span><span lang="mr">{t('appName')}</span></Link>
    <button className="icon-button mobile-menu" aria-label={t(menu ? 'ui.close' : 'ui.openPanel')} aria-expanded={menu} onClick={() => setMenu(!menu)}>{menu ? <X size={20} /> : <Menu size={20} />}</button>
    <nav className={`top-nav${menu ? ' nav-open' : ''}`} aria-label={t('ui.openPanel')}>
      {links.map(([to, key]) => <NavLink key={key} to={`${to}${explore && (to === '/' || to === '/destinations' || to === '/hidden-gems') && to === pathname ? search : ''}`}
        end={to === '/'} onClick={() => setMenu(false)}>{t(key)}</NavLink>)}
    </nav>
    <div className="header-actions">
      <GlobalSearch key={pathname} />
      <button className="language-button" aria-label={language === 'en' ? 'मराठी' : 'English'} onClick={() => setLanguage(language === 'en' ? 'mr' : 'en')}><Globe2 size={16} />{language === 'en' ? 'मराठी' : 'EN'}</button>
      <button className="icon-button header-icon" aria-label={t(theme === 'light' ? 'theme.dark' : 'theme.light')} title={t(theme === 'light' ? 'theme.dark' : 'theme.light')} onClick={toggleTheme}>{theme === 'light' ? <Moon size={19} /> : <Sun size={19} />}</button>
      <NavLink to="/favourites" className="icon-button header-icon" aria-label={t('nav.favourites')} title={t('nav.favourites')} onClick={() => setMenu(false)}><Heart size={19} /></NavLink>
      <NavLink to="/account" className="icon-button account-button" aria-label={t(user ? 'nav.profile' : 'nav.signIn')} title={t(user ? 'nav.profile' : 'nav.signIn')} onClick={() => setMenu(false)}><UserRound size={17} /></NavLink>
    </div>
  </div></header>
}

function App() {
  const { t } = useApp()
  const { pathname, hash } = useLocation()
  const [params, setParams] = useSearchParams()
  const detail = params.get('detail')
  const previousPath = useRef(pathname)
  useEffect(() => {
    if (previousPath.current !== pathname && !hash) window.scrollTo({ top: 0, behavior: 'instant' })
    previousPath.current = pathname
  }, [pathname, hash])
  function updateDetail(slug?: string) {
    setParams((previous) => {
      const next = new URLSearchParams(previous)
      if (slug) next.set('detail', slug)
      else next.delete('detail')
      return next
    }, { replace: !slug, preventScrollReset: true })
  }

  return <MotionConfig reducedMotion="user"><DistrictTransition>
    <a className="skip-link" href="#content">{t('ui.skip')}</a>
    <Header />
    <Suspense fallback={<main id="content" className="page-width secondary-page"><Loading /></main>}>
      <Routes>
        <Route path="/" element={<Explore />} />
        <Route path="/destinations" element={<Explore />} />
        <Route path="/hidden-gems" element={<Explore />} />
        <Route path="/account" element={<Account />} />
        <Route path="/favourites" element={<Favourites />} />
        <Route path="/trips" element={<Trips />} />
        <Route path="/admin" element={<Admin />} />
        <Route path="*" element={<main id="content" className="page-width secondary-page"><Link className="button primary" to="/">{t('map.backToState')}</Link></main>} />
      </Routes>
    </Suspense>
    <SiteFooter />
    <AnimatePresence>{detail && <DestinationDetails key={detail} slug={detail} onClose={() => updateDetail()} onOpen={updateDetail} />}</AnimatePresence>
  </DistrictTransition></MotionConfig>
}

createRoot(document.getElementById('root')!).render(<StrictMode><BrowserRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}><AppProvider><App /></AppProvider></BrowserRouter></StrictMode>)

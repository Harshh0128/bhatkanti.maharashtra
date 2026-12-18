import { useState, type FormEvent } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { CircleUserRound, LogOut } from 'lucide-react'
import { useApp } from '../context/app'
import type { Language } from '../types'
import { Failure, Loading } from '../components/common'

export default function Account() {
  const { t, user, checkingUser, authenticate, signOut, updateProfile, language } = useApp()
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const [register, setRegister] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [saved, setSaved] = useState(false)
  const next = params.get('next')
  const returnTo = next?.startsWith('/trips?') ? next : '/'

  async function work(action: () => Promise<void>) {
    setError('')
    setSaved(false)
    setBusy(true)
    try { await action() } catch (error) { setError((error as Error).message) } finally { setBusy(false) }
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    void work(async () => {
      if (user) {
        await updateProfile(String(data.get('name')).trim(), data.get('language') as Language)
        setSaved(true)
      } else {
        const fields: Record<string, string> = { email: String(data.get('email')).trim(), password: String(data.get('password')) }
        if (register) Object.assign(fields, { name: String(data.get('name')).trim(), preferred_language: language })
        await authenticate(register ? 'register' : 'login', fields)
        if (next) navigate(returnTo, { replace: true })
      }
    })
  }

  return <main id="content" className="page-width secondary-page"><section className="surface account-panel">
    <CircleUserRound size={29} className="section-icon" />
    <h1>{t(user ? 'nav.profile' : register ? 'auth.registerTitle' : 'auth.signInTitle')}</h1>
    {!user && <p className="muted">{t('auth.guestHint')}</p>}
    {checkingUser ? <Loading /> : <form className="stack-form" onSubmit={submit} key={user?.id ?? String(register)}>
      {(user || register) && <label>{t('auth.name')}<input name="name" autoComplete="name" required minLength={2} maxLength={120} defaultValue={user?.name} /></label>}
      <label>{t('auth.email')}<input type="email" name="email" autoComplete="email" required defaultValue={user?.email} readOnly={!!user} /></label>
      {user ? <label>{t('auth.language')}<select name="language" defaultValue={user.preferred_language}><option value="en">English</option><option value="mr">मराठी</option></select></label>
        : <label>{t('auth.password')}<input type="password" name="password" autoComplete={register ? 'new-password' : 'current-password'} required minLength={register ? 8 : 1} maxLength={128} /></label>}
      <button className="button primary" disabled={busy}>{t(user ? 'ui.save' : register ? 'auth.submitRegister' : 'auth.submitLogin')}</button>
      {!user && <button type="button" className="text-link" onClick={() => { setRegister(!register); setError('') }}>{t(register ? 'auth.switchToLogin' : 'auth.switchToRegister')}</button>}
    </form>}
    {user && <div className="button-row"><button className="button secondary" disabled={busy} onClick={() => void work(async () => { await signOut(); navigate('/') })}><LogOut size={17} />{t('nav.signOut')}</button>
      {next && <Link className="text-link" to={returnTo}>{t('nav.myTrips')}</Link>}
    </div>}
    {error && <Failure message={error} />}{saved && <p role="status">{t('ui.informationSaved')}</p>}
  </section></main>
}

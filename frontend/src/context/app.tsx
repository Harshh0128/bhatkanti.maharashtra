import { createContext, useContext, useEffect, useRef, useState, type ReactNode } from 'react'
import en from '../locales/en.json'
import mr from '../locales/mr.json'
import { uiEn, uiMr } from '../locales/ui'
import { editorialEn, editorialMr } from '../locales/editorial'
import { cinemaEn, cinemaMr } from '../locales/cinema'
import { api, ApiError } from '../services/api'
import type { DestinationCard, FavouriteItem, Language, ThemeMode, UserProfile } from '../types'

const dictionaries = { en: { ...en, ui: uiEn, editorial: editorialEn, cinema: cinemaEn }, mr: { ...mr, ui: uiMr, editorial: editorialMr, cinema: cinemaMr } }

function translate(language: Language, key: string, values: Record<string, string | number> = {}) {
  const find = (dictionary: unknown) => key.split('.').reduce<unknown>((lookup, part) =>
    typeof lookup === 'object' && lookup !== null ? (lookup as Record<string, unknown>)[part] : undefined, dictionary)
  const result = find(dictionaries[language]) ?? find(dictionaries.en)
  return (typeof result === 'string' ? result : key).replace(/{{(\w+)}}/g, (_, name: string) => String(values[name] ?? ''))
}

function stored<T>(key: string, fallback: T): T {
  try {
    const value = localStorage.getItem(key)
    return value ? JSON.parse(value) as T : fallback
  } catch {
    return fallback
  }
}

type AuthResponse = { user: UserProfile }
type Context = {
  language: Language; theme: ThemeMode; user: UserProfile | null; checkingUser: boolean;
  t: (key: string, values?: Record<string, string | number>) => string;
  name: (item: { name_en: string; name_mr?: string | null }) => string;
  setLanguage: (language: Language) => void; toggleTheme: () => void;
  authenticate: (action: 'login' | 'register', fields: Record<string, string>) => Promise<void>;
  updateProfile: (name: string, language: Language) => Promise<void>;
  signOut: () => Promise<void>;
  favourites: DestinationCard[]; favouriteError: string; favouritesLoading: boolean;
  refreshFavourites: () => void; toggleFavourite: (place: DestinationCard) => Promise<void>;
}

const AppContext = createContext<Context | null>(null)

export function AppProvider({ children }: { children: ReactNode }) {
  const [language, setLanguage] = useState<Language>(() => stored('maha-language', 'en'))
  const [theme, setTheme] = useState<ThemeMode>(() => stored('maha-theme', 'light'))
  const [user, setUser] = useState<UserProfile | null>(null)
  const [checkingUser, setCheckingUser] = useState(true)
  const [guest, setGuest] = useState<DestinationCard[]>(() => stored('maha-favourites', []))
  const [account, setAccount] = useState<DestinationCard[]>([])
  const [favouriteError, setFavouriteError] = useState('')
  const [favouritesLoading, setFavouritesLoading] = useState(false)
  const [favouritesRevision, setFavouritesRevision] = useState(0)
  const pending = useRef(new Set<number>())
  const accountId = useRef<number | null>(null)

  useEffect(() => {
    document.documentElement.lang = language
    localStorage.setItem('maha-language', JSON.stringify(language))
  }, [language])

  useEffect(() => {
    document.documentElement.classList.toggle('dark', theme === 'dark')
    localStorage.setItem('maha-theme', JSON.stringify(theme))
  }, [theme])

  useEffect(() => {
    localStorage.setItem('maha-favourites', JSON.stringify(guest))
  }, [guest])

  useEffect(() => {
    const controller = new AbortController()
    api<UserProfile>('/auth/me', { signal: controller.signal }).then((profile) => {
      if (!controller.signal.aborted) {
        accountId.current = profile.id
        setUser(profile)
      }
    }).catch(() => undefined).finally(() => {
      if (!controller.signal.aborted) setCheckingUser(false)
    })
    return () => controller.abort()
  }, [])

  const userId = user?.id
  useEffect(() => {
    if (!userId) return
    const controller = new AbortController()
    setFavouriteError('')
    setFavouritesLoading(true)
    api<FavouriteItem[]>('/favourites', { signal: controller.signal }).then((items) => {
      if (!controller.signal.aborted) setAccount(items.map((item) => item.destination))
    }).catch((error: Error) => {
      if (!controller.signal.aborted) setFavouriteError(error.message)
    }).finally(() => {
      if (!controller.signal.aborted) setFavouritesLoading(false)
    })
    return () => controller.abort()
  }, [userId, favouritesRevision])

  const favourites = user ? account : guest
  async function toggleFavourite(place: DestinationCard) {
    const saved = favourites.some((item) => item.id === place.id)
    const toggle = (items: DestinationCard[]) => saved ? items.filter((item) => item.id !== place.id) : [place, ...items]
    if (!user) {
      setGuest(toggle)
      return
    }
    if (pending.current.has(place.id) || favouritesLoading) return
    pending.current.add(place.id)
    try {
      if (saved) await api(`/favourites/${place.id}`, { method: 'DELETE' })
      else await api('/favourites', { method: 'POST', body: { destination_id: place.id } })
      if (accountId.current === user.id) setAccount(toggle)
    } catch (error) {
      if (error instanceof ApiError && (error.status === 409 || error.status === 404)) setFavouritesRevision((value) => value + 1)
      else throw error
    } finally {
      pending.current.delete(place.id)
    }
  }

  return <AppContext.Provider value={{
    language, theme, user, checkingUser, setLanguage,
    t: (key, values) => translate(language, key, values),
    name: (item) => (language === 'mr' && item.name_mr) || item.name_en,
    toggleTheme: () => setTheme((value) => value === 'light' ? 'dark' : 'light'),
    authenticate: async (action, fields) => {
      const { user: profile } = await api<AuthResponse>(`/auth/${action}`, { method: 'POST', body: fields })
      accountId.current = profile.id
      setUser(profile)
      setLanguage(profile.preferred_language)
    },
    updateProfile: async (name, preferred_language) => {
      const profile = await api<UserProfile>('/auth/me', { method: 'PUT', body: { name, preferred_language } })
      setUser(profile)
      setLanguage(profile.preferred_language)
    },
    signOut: async () => {
      await api('/auth/logout', { method: 'POST' })
      accountId.current = null
      setUser(null)
      setAccount([])
      setFavouriteError('')
      setFavouritesLoading(false)
    },
    favourites, favouriteError, favouritesLoading: !!user && favouritesLoading,
    refreshFavourites: () => setFavouritesRevision((value) => value + 1), toggleFavourite,
  }}>{children}</AppContext.Provider>
}

export function useApp() {
  const state = useContext(AppContext)
  if (!state) throw new Error('AppProvider is required')
  return state
}

import { useId, useState, type KeyboardEvent } from 'react'
import { ArrowUpRight, Search, X } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { useApp } from '../context/app'
import { useDebounced, useResource } from '../hooks/data'
import { query, type Params } from '../services/api'
import type { GlobalSearchResponse } from '../types'
import { Loading } from './common'
import { useDistrictTransition } from './cinema/DistrictTransition'

export function GlobalSearch() {
  const { t, name } = useApp()
  const navigate = useNavigate()
  const enterDistrict = useDistrictTransition()
  const listId = useId()
  const [value, setValue] = useState('')
  const [focused, setFocused] = useState(false)
  const [active, setActive] = useState(-1)
  const debounced = useDebounced(value.trim())
  const show = focused && value.trim().length >= 2
  const current = show && debounced === value.trim()
  const { data, error, loading, retry } = useResource<GlobalSearchResponse>(current ? `/search${query({ q: debounced, limit: 5 })}` : null)
  const results: { key: string; label: string; caption: string; path: string; params: Params }[] = data ? [
    ...data.districts.map((item) => ({ key: `district-${item.id}`, label: name(item), caption: t('search.districtsGroup'), path: '/', params: { district: item.slug } })),
    ...data.talukas.map((item) => ({ key: `taluka-${item.id}`, label: name(item), caption: `${t('search.talukasGroup')} · ${item.district_name_en}`, path: '/', params: { district: item.district_slug, taluka: item.slug } })),
    ...data.destinations.map((item) => ({ key: `place-${item.id}`, label: name(item), caption: `${t('search.destinationsGroup')} · ${item.district_name_en}`, path: '/', params: { district: item.district_slug, taluka: item.taluka_slug, place: item.slug, detail: item.slug } })),
    ...data.categories.map((item) => ({ key: `category-${item.id}`, label: name(item), caption: t('search.categoriesGroup'), path: '/destinations', params: { category: item.slug } })),
  ] : []

  function choose(index: number) {
    const option = results[index]
    if (!option) return
    const commit = () => navigate(`${option.path}${query(option.params)}`)
    if (option.key.startsWith('district-')) enterDistrict(String(option.params.district), commit, document.getElementById(`${listId}-${index}`))
    else commit()
    setFocused(false)
    setValue('')
    setActive(-1)
  }

  function keyboard(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === 'Escape') { setFocused(false); return }
    if (!results.length) return
    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault()
      const offset = event.key === 'ArrowDown' ? 1 : -1
      const next = active < 0 ? (offset > 0 ? 0 : results.length - 1) : (active + offset + results.length) % results.length
      setActive(next)
      document.getElementById(`${listId}-${next}`)?.scrollIntoView({ block: 'nearest' })
    }
    if (event.key === 'Enter') { event.preventDefault(); choose(active < 0 ? 0 : active) }
  }

  return <div className="global-search" onBlur={(event) => { if (!event.currentTarget.contains(event.relatedTarget)) setFocused(false) }}>
    <div className="search-field"><Search size={17} /><input aria-label={t('ui.search')} placeholder={t('ui.search')}
      maxLength={120} role="combobox" aria-autocomplete="list" aria-expanded={show} aria-controls={listId}
      aria-activedescendant={show && results[active] ? `${listId}-${active}` : undefined} value={value}
      onFocus={() => setFocused(true)} onChange={(event) => { setValue(event.target.value); setFocused(true); setActive(-1) }} onKeyDown={keyboard} />
      {value && <button className="icon-button clear-search" aria-label={t('dashboard.resetFilters')} onClick={() => { setValue(''); setActive(-1) }}><X size={15} /></button>}
    </div>
    {show && <div className="search-popover surface">
      {(!current || loading) && <Loading label={t('search.searching')} />}
      {error && <p className="message error" role="alert">{t('ui.searchError')} <button onClick={retry}>{t('map.retry')}</button></p>}
      {current && data && !results.length && <p className="message" role="status">{t('search.noResults')}</p>}
      <ul id={listId} role="listbox" aria-label={t('ui.search')}>
        {results.map((option, index) => <li key={option.key} id={`${listId}-${index}`} role="option" aria-selected={active === index}
          onMouseDown={(event) => event.preventDefault()} onClick={() => choose(index)}>
          <span><strong>{option.label}</strong><small>{option.caption}</small></span><ArrowUpRight size={15} />
        </li>)}
      </ul>
    </div>}
  </div>
}

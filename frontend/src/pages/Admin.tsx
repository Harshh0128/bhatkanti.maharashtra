import { useState, type FormEvent } from 'react'
import { ShieldCheck, Upload } from 'lucide-react'
import { useApp } from '../context/app'
import { clearMapCache, useDebounced, useResource } from '../hooks/data'
import { api, query } from '../services/api'
import type { Category, CoverageReport, DestinationDetail, DestinationListResponse, DistrictDetail, DistrictSummary, ReviewItem, Taluka } from '../types'
import { Failure, Loading } from '../components/common'

type Dataset = 'districts' | 'talukas' | 'categories' | 'destinations'
type Tab = Dataset | 'coverage' | 'import' | 'reviews'
type Field = { key: string; label: string; kind?: 'number' | 'text' | 'textarea' | 'boolean' | 'date' | 'select' | 'list'; required?: boolean; choices?: { value: string; label: string }[] }
type RecordData = Record<string, unknown>
const tabs: Tab[] = ['coverage', 'districts', 'talukas', 'categories', 'destinations', 'import', 'reviews']
const tabLabels: Record<Tab, string> = {
  coverage: 'admin.coverageTab', districts: 'search.districtsGroup', talukas: 'search.talukasGroup', categories: 'search.categoriesGroup',
  destinations: 'admin.destinationsTab', import: 'admin.importTab', reviews: 'admin.reviewsTab',
}
const basic: Field[] = [
  { key: 'name_en', label: 'English name', required: true }, { key: 'name_mr', label: 'Marathi name' }, { key: 'slug', label: 'Slug', required: true },
]
const location: Field[] = [
  { key: 'latitude', label: 'Latitude', kind: 'number' }, { key: 'longitude', label: 'Longitude', kind: 'number' }, { key: 'source_url', label: 'Source URL' },
]
const descriptions: Field[] = [
  { key: 'description_en', label: 'English description', kind: 'textarea', required: true }, { key: 'description_mr', label: 'Marathi description', kind: 'textarea' },
]

function fieldsFor(dataset: Dataset, districts: DistrictSummary[], talukas: Taluka[], categories: Category[], label: (record: { name_en: string; name_mr?: string | null }) => string): Field[] {
  const options = (records: (DistrictSummary | Taluka | Category)[]) => records.map((item) => ({ value: String(item.id), label: label(item) }))
  const districtField: Field = { key: 'district_id', label: 'District', kind: 'select', choices: options(districts), required: true }
  if (dataset === 'districts') return [...basic, ...location, { key: 'aliases', label: 'Aliases (one per line)', kind: 'list' },
    { key: 'division', label: 'Division' }, { key: 'description', label: 'Description', kind: 'textarea' }, { key: 'description_mr', label: 'Marathi description', kind: 'textarea' },
    { key: 'image_url', label: 'Image URL' }, { key: 'taluka_data_note', label: 'Taluka data note' }]
  if (dataset === 'talukas') return [districtField, ...basic, ...location]
  if (dataset === 'categories') return [...basic, { key: 'icon', label: 'Icon' }, { key: 'display_order', label: 'Display order', kind: 'number' }]
  return [districtField, { key: 'taluka_id', label: 'Taluka', kind: 'select', choices: options(talukas) },
    { key: 'category_id', label: 'Category', kind: 'select', choices: options(categories), required: true }, ...basic, ...descriptions,
    ...location.map((field) => ({ ...field, required: field.kind === 'number' })), { key: 'alternate_names', label: 'Alternate names' },
    { key: 'coordinates_verified', label: 'Verified coordinates', kind: 'boolean' }, { key: 'is_featured', label: 'Featured', kind: 'boolean' },
    { key: 'is_hidden_gem', label: 'Hidden gem', kind: 'boolean' }, { key: 'image_url', label: 'Image URL' },
    { key: 'image_attribution', label: 'Image attribution' }, { key: 'image_license', label: 'Image license' },
    { key: 'source_name', label: 'Source name' }, { key: 'last_verified_at', label: 'Last verified', kind: 'date' },
    { key: 'entry_fee', label: 'Entry fee' }, { key: 'opening_time', label: 'Opening time' }, { key: 'closing_time', label: 'Closing time' },
    { key: 'best_time_to_visit', label: 'Best season' }, { key: 'travel_information', label: 'Travel information', kind: 'textarea' },
    { key: 'historical_information', label: 'Historical information', kind: 'textarea' }, { key: 'historical_information_mr', label: 'Marathi historical information', kind: 'textarea' },
    { key: 'accessibility_information', label: 'Accessibility information', kind: 'textarea' }]
}

function RecordEditor({ dataset, record, districts, categories, defaultDistrict, onSave }: {
  dataset: Dataset; record?: RecordData; districts: DistrictSummary[]; categories: Category[]; defaultDistrict: string; onSave: () => void;
}) {
  const { t, name } = useApp()
  const [parent, setParent] = useState(String(record?.district_id ?? defaultDistrict))
  const talukas = useResource<Taluka[]>(parent && dataset === 'destinations' ? `/districts/${encodeURIComponent(parent)}/talukas` : null)
  const fields = fieldsFor(dataset, districts, talukas.data ?? [], categories, name)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const existing = record?.id

  async function run(action: () => Promise<unknown>) {
    setBusy(true)
    setError('')
    try { await action(); onSave() } catch (error) { setError((error as Error).message) } finally { setBusy(false) }
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    const body: RecordData = {}
    for (const field of fields) {
      const value = String(data.get(field.key) ?? '').trim()
      if (field.kind === 'boolean') body[field.key] = data.has(field.key)
      else if (field.kind === 'list') body[field.key] = value.split('\n').map((line) => line.trim()).filter(Boolean)
      else if (field.kind === 'number' || field.kind === 'select') body[field.key] = value ? Number(value) : null
      else body[field.key] = value || null
    }
    if (dataset === 'categories') { body.icon ||= 'MapPin'; body.display_order ??= 0 }
    if (dataset === 'talukas') body.has_verified_boundary = record?.has_verified_boundary ?? false
    if (dataset === 'districts') body.has_verified_taluka_map = record?.has_verified_taluka_map ?? false
    void run(() => api(`/admin/${dataset}${existing ? `/${existing}` : ''}`, { method: existing ? 'PUT' : 'POST', body }))
  }

  return <form className="surface editor-panel stack-form" onSubmit={submit}>
    <h2>{existing ? String(record?.name_en) : `New ${dataset === 'categories' ? 'category' : dataset.slice(0, -1)}`}</h2>
    <div className="form-grid">{fields.map(({ key, label, kind, required, choices }) => {
      const value = String(record?.[key] ?? '')
      const isRequired = required || key === 'name_mr' && (dataset === 'districts' || dataset === 'categories')
      if (kind === 'boolean') return <label className="check-label" key={key}><input type="checkbox" name={key} defaultChecked={Boolean(record?.[key])} />{label}</label>
      return <label key={key}>{label}
        {kind === 'select' ? key === 'district_id' ? <select name={key} value={parent} onChange={(event) => setParent(event.target.value)} required><option value="">—</option>{choices?.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}</select>
          : <select key={`${key}/${parent}/${(choices ?? []).length}`} name={key} defaultValue={key === 'taluka_id' && parent !== String(record?.district_id) ? '' : value} required={isRequired}><option value="">—</option>{choices?.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}</select>
          : kind === 'textarea' || kind === 'list' ? <textarea name={key} defaultValue={kind === 'list' && Array.isArray(record?.[key]) ? (record[key] as string[]).join('\n') : value} required={isRequired} rows={3} />
            : <input name={key} type={kind === 'number' || kind === 'date' ? kind : 'text'} step={kind === 'number' ? 'any' : undefined} defaultValue={value} required={isRequired}
              pattern={key === 'slug' ? '[a-z0-9\\-]+' : undefined} readOnly={key === 'slug' && !!(record?.has_verified_boundary || record?.has_verified_taluka_map)} />}
      </label>
    })}</div>
    {talukas.error && <Failure message={talukas.error.message} retry={talukas.retry} />}
    <div className="button-row"><button className="button primary" disabled={busy || talukas.loading || !!talukas.error}>{t('ui.save')}</button>
      {!!existing && !record?.has_verified_boundary && !record?.has_verified_taluka_map && <button className="button danger" type="button" disabled={busy}
        onClick={() => { if (window.confirm(t('ui.deleteRecord'))) void run(() => api(`/admin/${dataset}/${existing}`, { method: 'DELETE' })) }}>{t('ui.remove')}</button>}
    </div>
    {error && <Failure message={error} />}
  </form>
}

function Records({ dataset }: { dataset: Dataset }) {
  const { t, name } = useApp()
  const [selection, setSelection] = useState('')
  const [district, setDistrict] = useState('')
  const [filter, setFilter] = useState('')
  const [page, setPage] = useState(1)
  const [notice, setNotice] = useState('')
  const term = useDebounced(filter)
  const districts = useResource<DistrictSummary[]>('/districts')
  const categories = useResource<Category[]>('/categories')
  const talukas = useResource<Taluka[]>(dataset === 'talukas' && district ? `/districts/${district}/talukas` : null)
  const destinations = useResource<DestinationListResponse>(dataset === 'destinations' ? `/destinations${query({ q: term, page, page_size: 20 })}` : null)
  const destination = useResource<DestinationDetail>(dataset === 'destinations' && selection && selection !== 'new' ? `/destinations/${selection}` : null)
  const detail = useResource<DistrictDetail>(dataset === 'districts' && selection && selection !== 'new' ? `/districts/${selection}` : null)
  const active = dataset === 'districts' ? districts : dataset === 'categories' ? categories : dataset === 'talukas' ? talukas : destinations
  const list = dataset === 'destinations' ? destinations.data?.items : dataset === 'districts' ? districts.data : dataset === 'categories' ? categories.data : talukas.data
  const current = list?.find((item) => String(item.id) === selection)
  const record = destination.data ? { ...destination.data, district_id: destination.data.district.id, taluka_id: destination.data.taluka?.id, category_id: destination.data.category.id } : detail.data ?? current

  function select(id: string) { setSelection(id); setNotice('') }
  function saved() { clearMapCache(); setSelection(''); setNotice(t('ui.informationSaved')); active.retry() }

  return <div className="work-grid">
    <section className="surface editor-panel">
      <div className="button-row"><h2>{t(tabLabels[dataset])}</h2><button className="button secondary small" onClick={() => select('new')}>New</button></div>
      {dataset === 'talukas' && <label className="stack-form">{t('map.districtSelectorLabel')}<select value={district} onChange={(event) => { setDistrict(event.target.value); select('') }}>
        <option value="">—</option>{districts.data?.map((item) => <option key={item.id} value={item.id}>{name(item)}</option>)}
      </select></label>}
      {dataset === 'destinations' && <input aria-label={t('ui.filter')} placeholder={t('ui.filter')} value={filter} onChange={(event) => { setFilter(event.target.value); setPage(1) }} />}
      {active.loading && <Loading />}{active.error && <Failure message={active.error.message} retry={active.retry} />}
      <ul className="record-list">{list?.map((item) => <li key={item.id}><button onClick={() => select(String(item.id))} aria-pressed={selection === String(item.id)}>{name(item)}<span>{item.slug}</span></button></li>)}</ul>
      {dataset === 'destinations' && !!destinations.data && destinations.data.total_pages > 1 && <div className="button-row">
        <button className="button small secondary" disabled={page === 1} onClick={() => setPage(page - 1)}>{t('dashboard.previousPage')}</button>
        <button className="button small secondary" disabled={page >= destinations.data.total_pages} onClick={() => setPage(page + 1)}>{t('dashboard.nextPage')}</button>
      </div>}
    </section>
    <div>
      {notice && <p className="message" role="status">{notice}</p>}
      {(destination.loading || detail.loading) && <Loading />}
      {destination.error && <Failure message={destination.error.message} retry={destination.retry} />}
      {detail.error && <Failure message={detail.error.message} retry={detail.retry} />}
      {(selection === 'new' || record && !destination.loading && !detail.loading && !destination.error && !detail.error) && <RecordEditor key={`${dataset}/${selection}`} dataset={dataset} record={record as RecordData | undefined}
        defaultDistrict={district} districts={districts.data ?? []} categories={categories.data ?? []} onSave={saved} />}
    </div>
  </div>
}

function Coverage() {
  const { t, name } = useApp()
  const report = useResource<CoverageReport>('/admin/coverage')
  return <section className="surface editor-panel">
    <h2>{t('admin.coverageTab')}</h2>
    {report.loading && <Loading />}{report.error && <Failure message={report.error.message} retry={report.retry} />}
    {report.data && <><div className="button-row coverage-totals">
      <span>{report.data.districts_with_taluka_maps}/{report.data.total_districts} {t('ui.districts')}</span>
      <span>{report.data.talukas_with_boundaries}/{report.data.total_talukas} {t('ui.talukas')}</span>
      <span>{report.data.verified_destinations}/{report.data.total_destinations} {t('ui.places')}</span>
    </div><div className="table-scroll"><table><thead><tr><th>{t('search.districtsGroup')}</th><th>{t('search.talukasGroup')}</th><th>{t('search.destinationsGroup')}</th></tr></thead>
      <tbody>{report.data.districts.map((district) => <tr key={district.district_id}><td>{name(district)}</td><td>{district.talukas_with_boundaries}/{district.taluka_count}</td><td>{district.destination_count}</td></tr>)}</tbody></table></div></>}
  </section>
}

function BulkImport() {
  const { t } = useApp()
  const [result, setResult] = useState<{ created: number; updated: number; skipped_duplicates: number; errors: string[] }>()
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    const update = form.has('update_existing')
    form.delete('update_existing')
    setBusy(true); setResult(undefined); setError('')
    try { setResult(await api(`/admin/import${query({ update_existing: update })}`, { method: 'POST', body: form })); clearMapCache() }
    catch (error) { setError((error as Error).message) } finally { setBusy(false) }
  }
  return <section className="surface editor-panel"><h2>{t('admin.importTab')}</h2><form className="stack-form" onSubmit={submit}>
    <label>CSV or JSON file · 5 MB maximum<input name="file" type="file" accept=".csv,.json" required /></label>
    <label className="check-label"><input name="update_existing" type="checkbox" />Update matching destinations</label>
    <button className="button primary" disabled={busy}><Upload size={16} />Import destinations</button>
  </form>{error && <Failure message={error} />}{result && <div role="status"><p>{result.created} created · {result.updated} updated · {result.skipped_duplicates} duplicates skipped</p>
    <ul className="import-errors">{result.errors.map((item, index) => <li key={index}>{item}</li>)}</ul></div>}</section>
}

function Moderation() {
  const { t } = useApp()
  const records = useResource<ReviewItem[]>('/admin/reviews')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState<number>()
  async function moderate(id: number, state?: string) {
    if (!state && !window.confirm(t('ui.deleteRecord'))) return
    setBusy(id); setError('')
    try {
      await api(`/admin/reviews/${id}`, state ? { method: 'PATCH', body: { status: state } } : { method: 'DELETE' })
      records.retry()
    } catch (error) { setError((error as Error).message) } finally { setBusy(undefined) }
  }
  return <section className="surface editor-panel"><h2>{t('admin.reviewsTab')}</h2>
    {records.loading && <Loading />}{records.error && <Failure message={records.error.message} retry={records.retry} />}{error && <Failure message={error} />}
    {records.data?.length === 0 && <p>{t('dashboard.noReviewsYet')}</p>}
    {records.data?.map((item) => <article className="review" key={item.id}>
      <strong>{item.destination_name_en} · {item.user_name}</strong><span>{item.rating}/5</span><p>{item.comment}</p>
      <div className="button-row"><select aria-label="Review status" value={item.status} disabled={busy !== undefined} onChange={(event) => void moderate(item.id, event.target.value)}>
        <option value="published">Published</option><option value="hidden">Hidden</option><option value="flagged">Flagged</option>
      </select><button className="button danger small" disabled={busy !== undefined} onClick={() => void moderate(item.id)}>{t('ui.remove')}</button></div>
    </article>)}
  </section>
}

export default function Admin() {
  const { t, user, checkingUser } = useApp()
  const [tab, setTab] = useState<Tab>('coverage')
  return <main id="content" className="page-width secondary-page">
    <div className="secondary-heading"><ShieldCheck size={26} /><h1>{t('admin.title')}</h1></div>
    {checkingUser ? <Loading /> : user?.role !== 'admin' ? <Failure message={t('admin.unauthorized')} /> : <>
      <nav className="admin-tabs" aria-label={t('nav.admin')}>{tabs.map((value) => <button key={value} className="pill" aria-pressed={value === tab} onClick={() => setTab(value)}>{t(tabLabels[value])}</button>)}</nav>
      {tab === 'coverage' ? <Coverage /> : tab === 'import' ? <BulkImport /> : tab === 'reviews' ? <Moderation /> : <Records key={tab} dataset={tab} />}
    </>}
  </main>
}

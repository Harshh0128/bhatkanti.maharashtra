import { useState, type FormEvent } from 'react'
import { Star } from 'lucide-react'
import { useApp } from '../context/app'
import { useResource } from '../hooks/data'
import { api } from '../services/api'
import type { ReviewItem } from '../types'
import { Failure, Loading } from './common'

export function Reviews({ slug, onChanged }: { slug: string; onChanged: () => void }) {
  const { t, user } = useApp()
  const path = `/destinations/${encodeURIComponent(slug)}/reviews`
  const reviews = useResource<ReviewItem[]>(path)
  const mine = useResource<ReviewItem | null>(user ? `${path}/mine` : null)
  const own = mine.data
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    await save(() => api(own ? `/reviews/${own.id}` : path, { method: own ? 'PUT' : 'POST', body: { rating: Number(form.get('rating')), comment: form.get('comment') } }))
  }

  async function save(action: () => Promise<unknown>) {
    setBusy(true)
    setError('')
    try { await action(); reviews.retry(); mine.retry(); onChanged() } catch (error) { setError((error as Error).message) } finally { setBusy(false) }
  }

  return <section className="detail-section reviews">
    <h3>{t('detail.reviewsTitle')}</h3>
    {reviews.loading && <Loading />}
    {reviews.error && <Failure message={reviews.error.message} retry={reviews.retry} />}
    {reviews.data?.length === 0 && <p className="muted">{t('dashboard.noReviewsYet')}</p>}
    {reviews.data?.map((review) => <article className="review" key={review.id}>
      <strong>{review.user_name}</strong><span><Star size={15} /> {review.rating}/5</span>{review.comment && <p>{review.comment}</p>}
    </article>)}
    {mine.error && <Failure message={mine.error.message} retry={mine.retry} />}
    {user && own !== undefined && <form className="stack-form" onSubmit={submit} key={own?.updated_at ?? 'new'}>
      {own && own.status !== 'published' && <p className="message" role="status">{t('ui.pendingReview')}</p>}
      <label>{t('detail.ratingLabel')}<select name="rating" aria-label={t('detail.ratingLabel')} required defaultValue={own?.rating ?? ''}><option value="" disabled>—</option>{[5, 4, 3, 2, 1].map((value) => <option key={value} value={value}>{value}/5</option>)}</select></label>
      <textarea name="comment" aria-label={t('detail.writeReview')} placeholder={t('detail.commentPlaceholder')} maxLength={2000} defaultValue={own?.comment ?? ''} />
      <div className="button-row"><button className="button primary" disabled={busy}>{t(own ? 'detail.updateReview' : 'detail.submitReview')}</button>
        {own && <button type="button" className="button secondary" disabled={busy} onClick={() => {
          if (window.confirm(t('ui.deleteReview'))) void save(() => api(`/reviews/${own.id}`, { method: 'DELETE' }))
        }}>{t('detail.deleteReview')}</button>}</div>
    </form>}
    {!user && <p className="muted">{t('detail.signInToReview')}</p>}
    {error && <Failure message={error} />}
  </section>
}

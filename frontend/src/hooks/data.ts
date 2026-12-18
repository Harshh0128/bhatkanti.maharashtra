import { useEffect, useState } from 'react'
import { api } from '../services/api'

const mapCache = new Map<string, unknown>()

export function clearMapCache() {
  mapCache.clear()
}

type Resource<T> = { path: string; revision: number; data?: T; error?: Error }

function loadApi<T>(path: string, signal: AbortSignal) {
  return api<T>(path, { signal })
}

export function useResource<T>(path: string | null, cache = false, load: (path: string, signal: AbortSignal) => Promise<T> = loadApi) {
  const [revision, setRevision] = useState(0)
  const [result, setResult] = useState<Resource<T>>()
  useEffect(() => {
    if (!path) return
    const controller = new AbortController()
    if (cache && mapCache.has(path)) return
    load(path, controller.signal).then((data) => {
      if (controller.signal.aborted) return
      if (cache) mapCache.set(path, data)
      setResult({ path, revision, data })
    }).catch((error: Error) => {
      if (!controller.signal.aborted) setResult({ path, revision, error })
    })
    return () => controller.abort()
  }, [path, revision, cache, load])

  const current = result?.path === path && result.revision === revision ? result : undefined
  const data = (cache && path ? mapCache.get(path) as T | undefined : undefined) ?? current?.data
  return {
    data, error: current?.error, loading: !!path && data === undefined && !current?.error,
    retry: () => {
      if (path) mapCache.delete(path)
      setRevision((value) => value + 1)
    },
  }
}

export function useDebounced(value: string, delay = 250) {
  const [current, setCurrent] = useState(value)
  useEffect(() => {
    const timer = window.setTimeout(() => setCurrent(value), delay)
    return () => window.clearTimeout(timer)
  }, [value, delay])
  return current
}

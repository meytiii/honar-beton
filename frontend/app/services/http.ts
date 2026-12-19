import { ApiError } from './errors'
import { mockHandle } from '~/mocks/handlers'

export interface RequestOptions {
  body?: unknown
  query?: Record<string, string | number | boolean | undefined | null>
  /** Send a fresh Idempotency-Key header (required by backend for order/quote/deposit writes). */
  idempotency?: boolean
  headers?: Record<string, string>
}

const ACCESS_KEY = 'hb.access'
const REFRESH_KEY = 'hb.refresh'

export function getAccessToken(): string | null {
  if (typeof localStorage === 'undefined') return null
  return localStorage.getItem(ACCESS_KEY)
}

export function setTokens(access: string | null, refresh?: string | null) {
  if (typeof localStorage === 'undefined') return
  if (access) localStorage.setItem(ACCESS_KEY, access)
  else localStorage.removeItem(ACCESS_KEY)
  if (refresh !== undefined) {
    if (refresh) localStorage.setItem(REFRESH_KEY, refresh)
    else localStorage.removeItem(REFRESH_KEY)
  }
}

export function clearTokens() {
  if (typeof localStorage === 'undefined') return
  localStorage.removeItem(ACCESS_KEY)
  localStorage.removeItem(REFRESH_KEY)
}

export function isMockMode(): boolean {
  return Boolean(useRuntimeConfig().public.useMock)
}

function uuid(): string {
  if (typeof crypto !== 'undefined' && 'randomUUID' in crypto) return crypto.randomUUID()
  return `idem-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 10)}`
}

function cleanQuery(query: RequestOptions['query']): Record<string, string | undefined> {
  const out: Record<string, string | undefined> = {}
  if (!query) return out
  for (const [k, v] of Object.entries(query)) {
    if (v === undefined || v === null || v === '') continue
    out[k] = String(v)
  }
  return out
}

function toApiError(err: any): ApiError {
  const status: number = err?.status ?? err?.response?.status ?? err?.statusCode ?? 0
  const data = err?.data ?? err?.response?._data
  if (data?.error && typeof data.error === 'object') {
    return new ApiError(status || 400, String(data.error.code ?? 'ERROR'), String(data.error.message ?? 'خطایی رخ داد.'), data.error.details ?? {})
  }
  if (status === 0) return new ApiError(0, 'NETWORK_ERROR', 'ارتباط با سرور برقرار نشد. اتصال اینترنت را بررسی کنید.')
  return new ApiError(status || 500, 'SERVER_ERROR', 'خطایی در سرور رخ داد. لطفاً دوباره تلاش کنید.')
}

let refreshPromise: Promise<string | null> | null = null

async function refreshAccessToken(): Promise<string | null> {
  if (typeof localStorage === 'undefined') return null
  const refresh = localStorage.getItem(REFRESH_KEY)
  if (!refresh) return null
  if (!refreshPromise) {
    const config = useRuntimeConfig()
    refreshPromise = $fetch<{ access: string }>('/auth/token/refresh/', {
      baseURL: String(config.public.apiBase || '').replace(/\/$/, ''),
      method: 'POST',
      body: { refresh },
    })
      .then((res) => {
        setTokens(res.access)
        return res.access
      })
      .catch(() => {
        clearTokens()
        return null
      })
      .finally(() => {
        refreshPromise = null
      })
  }
  return refreshPromise
}

async function realRequest<T>(
  method: string,
  path: string,
  opts: RequestOptions,
  retried = false,
  idempotencyKey?: string,
): Promise<T> {
  const config = useRuntimeConfig()
  const headers: Record<string, string> = { Accept: 'application/json', ...opts.headers }
  const token = getAccessToken()
  if (token) headers.Authorization = `Bearer ${token}`
  const hasBody = opts.body !== undefined
  const isFormData = typeof FormData !== 'undefined' && opts.body instanceof FormData
  if (hasBody && !isFormData) headers['Content-Type'] = 'application/json'
  const idemKey = opts.idempotency ? (idempotencyKey ?? uuid()) : undefined
  if (idemKey) headers['Idempotency-Key'] = idemKey

  try {
    return await $fetch<T>(path, {
      baseURL: String(config.public.apiBase || '').replace(/\/$/, ''),
      method: method as any,
      body: hasBody ? (opts.body as any) : undefined,
      query: cleanQuery(opts.query),
      headers,
    })
  } catch (err: any) {
    const status: number = err?.status ?? err?.response?.status ?? 0
    if (status === 401 && !retried && !path.startsWith('/auth/')) {
      const nextAccess = await refreshAccessToken()
      if (nextAccess) {
        return realRequest<T>(method, path, opts, true, idemKey)
      }
    }
    throw toApiError(err)
  }
}

export async function apiRequest<T>(method: string, path: string, opts: RequestOptions = {}): Promise<T> {
  if (isMockMode()) {
    return mockHandle<T>(method, path, {
      body: opts.body,
      query: cleanQuery(opts.query),
      headers: opts.headers,
    })
  }
  return realRequest<T>(method, path, opts)
}

/** Downloads a binary file (XLSX export/template) through the same mock/real switch as apiRequest. */
export async function apiDownload(path: string, query?: RequestOptions['query']): Promise<Blob> {
  if (isMockMode()) {
    return mockHandle<Blob>('GET', path, { query: cleanQuery(query) })
  }
  const config = useRuntimeConfig()
  const baseURL = String(config.public.apiBase || '').replace(/\/$/, '')
  const load = async () => {
    const headers: Record<string, string> = { Accept: '*/*' }
    const token = getAccessToken()
    if (token) headers.Authorization = `Bearer ${token}`
    return $fetch<Blob>(path, { baseURL, method: 'GET', query: cleanQuery(query), headers, responseType: 'blob' })
  }
  try {
    return await load()
  } catch (err: any) {
    const status: number = err?.status ?? err?.response?.status ?? 0
    if (status === 401) {
      const nextAccess = await refreshAccessToken()
      if (nextAccess) return load()
    }
    throw toApiError(err)
  }
}

// Thin wrapper around the backend endpoints. All network calls live here so
// components never touch fetch() directly.
//
// Every request carries the UI language (`lang`) so the backend can write the
// AI explanations and error messages in it, and the CSRF header
// `X-Requested-With: ClauseCheck` (a cross-site form cannot send it; the
// backend requires it on sign-in/up/out, plan changes and signed-in analyses).
// The session cookie is HttpOnly: JavaScript never sees it, fetch sends it
// automatically because the API is same-origin (Vite proxies /api in dev).

// Optional API origin for split deployments (e.g. https://api.example.com).
const API_BASE = (import.meta.env?.VITE_API_BASE || '').replace(/\/+$/, '')

export const CSRF_HEADER = { 'X-Requested-With': 'ClauseCheck' }

// Analysis can take a while when the model is busy; give up after this long.
export const REQUEST_TIMEOUT_MS = 150_000

/** Error with a machine-readable `code` so the UI can show a translated message. */
export class ApiError extends Error {
  constructor(code, message = '', extra = {}) {
    super(message)
    this.code = code // 'network' | 'timeout' | 'aborted' | 'server'
    this.status = extra.status ?? null
    this.retryAfter = extra.retryAfter ?? null // seconds, from the Retry-After header
    this.quotaExceeded = extra.quotaExceeded ?? false // 402 monthly plan limit (X-Quota-Exceeded)
    this.usage = extra.usage ?? null // {plan, used, limit, period} sent with a 402
  }
}

function parseRetryAfter(res) {
  const n = Number.parseInt(res.headers.get('Retry-After') ?? '', 10)
  return Number.isFinite(n) && n > 0 ? n : null
}

/**
 * fetch + JSON body, with a timeout and an optional caller-supplied AbortSignal.
 * Throws ApiError: 'aborted' (caller cancelled), 'timeout', 'network', 'server'.
 */
async function request(path, options = {}, signal = null) {
  const controller = new AbortController()
  let timedOut = false
  const timer = setTimeout(() => {
    timedOut = true
    controller.abort()
  }, REQUEST_TIMEOUT_MS)
  const onAbort = () => controller.abort()
  if (signal) {
    if (signal.aborted) controller.abort()
    else signal.addEventListener('abort', onAbort, { once: true })
  }

  try {
    const res = await fetch(`${API_BASE}${path}`, {
      credentials: 'same-origin',
      ...options,
      headers: { ...CSRF_HEADER, ...(options.headers ?? {}) },
      signal: controller.signal,
    })
    if (!res.ok) {
      const data = await res.json().catch(() => ({}))
      throw new ApiError('server', typeof data.detail === 'string' ? data.detail : '', {
        status: res.status,
        retryAfter: parseRetryAfter(res),
        quotaExceeded: res.status === 402 && res.headers.get('X-Quota-Exceeded') === '1',
        usage: data.usage ?? null,
      })
    }
    return await res.json()
  } catch (err) {
    if (err instanceof ApiError) throw err
    if (timedOut) throw new ApiError('timeout')
    if (signal?.aborted) throw new ApiError('aborted')
    throw new ApiError('network')
  } finally {
    clearTimeout(timer)
    signal?.removeEventListener('abort', onAbort)
  }
}

/** POST the contract (file and/or pasted text) for analysis. Step 1 -> 5 of the pipeline. */
export function analyzeContract({ file = null, text = '', lang = 'en', signal = null }) {
  const form = new FormData()
  if (file) form.append('file', file)
  if (text) form.append('text', text)
  form.append('lang', lang)
  return request(`/api/analyze?lang=${encodeURIComponent(lang)}`, { method: 'POST', body: form }, signal)
}

/** Fetch the bundled sample contract (used by "See Example Analysis"). */
export function fetchSample(lang = 'en', signal = null) {
  return request(`/api/sample?lang=${encodeURIComponent(lang)}`, {}, signal)
}

/** Compare two pasted versions or two uploaded files (same error handling as analyze). */
export function compareContracts({ v1 = '', v2 = '', files = null, lang = 'en', signal = null }) {
  const query = `?lang=${encodeURIComponent(lang)}`
  if (files?.[0] && files?.[1]) {
    const form = new FormData()
    form.append('v1', files[0])
    form.append('v2', files[1])
    return request(`/api/compare/files${query}`, { method: 'POST', body: form }, signal)
  }
  return request(
    `/api/compare${query}`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ v1, v2 }),
    },
    signal,
  )
}

// --- Accounts and plans (S4-05) ------------------------------------------------

const json = (body) => ({
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(body ?? {}),
})

/** {signed_in, email?, plan, used, limit, period, plans_enabled} — works for guests too. */
export function fetchAccount(signal = null) {
  return request('/api/account', {}, signal)
}

export function signUp({ email, password, lang = 'en' }) {
  return request(`/api/auth/signup?lang=${encodeURIComponent(lang)}`, json({ email, password }))
}

export function signIn({ email, password, lang = 'en' }) {
  return request(`/api/auth/signin?lang=${encodeURIComponent(lang)}`, json({ email, password }))
}

export function signOut(lang = 'en') {
  return request(`/api/auth/signout?lang=${encodeURIComponent(lang)}`, json({}))
}

/** DEMO checkout: switches the plan immediately, no payment. Returns the new account state. */
export function changePlan(plan, lang = 'en') {
  return request(`/api/account/plan?lang=${encodeURIComponent(lang)}`, json({ plan }))
}

/** {plans: [{id, price_kzt, monthly_limit}], currency, plans_enabled} */
export function fetchPlans(signal = null) {
  return request('/api/plans', {}, signal)
}

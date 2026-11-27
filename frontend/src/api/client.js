/**
 * Client HTTP unique pour toute l'API /api/v1.
 * - cookies de session (same-origin) + en-tête X-CSRFToken pour les écritures ;
 * - erreurs normalisées en ApiError (format {"error": {code, message, details}}).
 */
const BASE = '/api/v1/'

let csrfToken = null

export class ApiError extends Error {
  constructor(status, code, message, details) {
    super(message)
    this.status = status
    this.code = code
    this.details = details
  }
}

export function setCsrfToken(token) {
  csrfToken = token
}

async function ensureCsrf() {
  if (!csrfToken) {
    const res = await fetch(BASE + 'auth/csrf/', { credentials: 'same-origin' })
    csrfToken = (await res.json()).csrf_token
  }
  return csrfToken
}

export function buildQuery(params) {
  const qs = new URLSearchParams()
  Object.entries(params || {}).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== '') qs.append(k, v)
  })
  const s = qs.toString()
  return s ? '?' + s : ''
}

export async function api(path, { method = 'GET', body, params, form } = {}) {
  const headers = { Accept: 'application/json' }
  const init = { method, credentials: 'same-origin', headers }
  if (method !== 'GET') headers['X-CSRFToken'] = await ensureCsrf()
  if (form) {
    init.body = form // FormData : le navigateur fixe le Content-Type
  } else if (body !== undefined) {
    headers['Content-Type'] = 'application/json'
    init.body = JSON.stringify(body)
  }
  let res
  try {
    res = await fetch(BASE + path + buildQuery(params), init)
  } catch {
    throw new ApiError(0, 'network_error', 'Le serveur est injoignable.')
  }
  if (res.status === 204) return null
  const data = await res.json().catch(() => null)
  if (!res.ok) {
    const e = data?.error || {}
    throw new ApiError(res.status, e.code || 'error', e.message || `Erreur ${res.status}`, e.details)
  }
  return data
}

export const get = (path, params) => api(path, { params })
export const post = (path, body) => api(path, { method: 'POST', body })
export const put = (path, body) => api(path, { method: 'PUT', body })
export const patch = (path, body) => api(path, { method: 'PATCH', body })
export const del = (path) => api(path, { method: 'DELETE' })

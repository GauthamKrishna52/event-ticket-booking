export class ApiError extends Error {
  constructor(status, detail) {
    super(typeof detail === 'string' ? detail : `Request failed (${status}).`)
    this.name = 'ApiError'
    this.status = status
    this.detail = detail
  }
}

export async function apiRequest(path, { token, json, ...options } = {}) {
  const url = new URL(path, window.location.origin)
  if (url.origin !== window.location.origin || !url.pathname.startsWith('/api/')) {
    throw new TypeError('Expected a same-origin API URL.')
  }

  const headers = new Headers(options.headers)
  headers.set('Accept', 'application/json')
  if (token) headers.set('Authorization', `Bearer ${token}`)
  if (json !== undefined) {
    headers.set('Content-Type', 'application/json')
    options.body = JSON.stringify(json)
  }

  const response = await fetch(url, { ...options, headers, redirect: 'error' })
  const content = response.headers.get('content-type')
  const data = content?.includes('application/json') ? await response.json() : null
  if (!response.ok) throw new ApiError(response.status, data?.detail)
  return data
}

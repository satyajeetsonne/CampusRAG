const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api'
).replace(/\/+$/, '')

export class ApiError extends Error {
  constructor(message, code, status) {
    super(message)
    this.name = 'ApiError'
    this.code = code
    this.status = status
  }
}

function getClientId() {
  const storageKey = 'campusrag-client-id'
  let clientId = window.localStorage.getItem(storageKey)
  const uuidPattern =
    /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i

  if (!clientId || !uuidPattern.test(clientId)) {
    clientId = window.crypto.randomUUID()
    window.localStorage.setItem(storageKey, clientId)
  }

  return clientId
}

function errorMessage(detail, fallback) {
  if (typeof detail === 'string' && detail) return detail
  if (Array.isArray(detail)) {
    return detail
      .map((item) => item.msg)
      .filter(Boolean)
      .join(', ') || fallback
  }
  if (detail && typeof detail === 'object' && typeof detail.message === 'string') {
    return detail.message
  }
  return fallback
}

async function request(path, { method = 'GET', body, client = false, admin = false } = {}) {
  const headers = new Headers({ Accept: 'application/json' })

  if (client) headers.set('X-Client-ID', getClientId())
  if (admin) {
    const adminKey = window.sessionStorage.getItem('campusrag-admin-key')
    if (!adminKey) {
      throw new ApiError('Enter the admin key to manage documents.', 'ADMIN_KEY_REQUIRED', 401)
    }
    headers.set('X-Admin-Key', adminKey)
  }

  if (body !== undefined && !(body instanceof FormData)) {
    headers.set('Content-Type', 'application/json')
  }

  let response
  try {
    response = await fetch(`${API_BASE_URL}/${path.replace(/^\/+/, '')}`, {
      method,
      headers,
      body:
        body === undefined || body instanceof FormData
          ? body
          : JSON.stringify(body),
    })
  } catch {
    throw new ApiError(
      'Unable to reach the backend. Check that it is running and try again.',
      'NETWORK_ERROR',
      0,
    )
  }

  if (response.status === 204) return null

  const responseText = await response.text()
  let data = null
  if (responseText) {
    try {
      data = JSON.parse(responseText)
    } catch {
      if (response.ok) {
        throw new ApiError(
          'The backend returned an invalid response.',
          'INVALID_RESPONSE',
          response.status,
        )
      }
    }
  }

  if (!response.ok) {
    const fallback = `Request failed (${response.status}).`
    const message = errorMessage(data?.detail ?? data?.message, fallback)
    if (response.status === 401) {
      window.dispatchEvent(new CustomEvent('campusrag-admin-unauthorized'))
    }
    throw new ApiError(
      message,
      data?.code ?? `HTTP_${response.status}`,
      response.status,
    )
  }

  return data
}

export const api = {
  health: () => request('health'),

  createSession: () => request('sessions', { method: 'POST', client: true }),
  listSessions: () => request('sessions', { client: true }),
  getSessionMessages: (sessionId) =>
    request(`sessions/${encodeURIComponent(sessionId)}/messages`, {
      client: true,
    }),
  deleteSession: (sessionId) =>
    request(`sessions/${encodeURIComponent(sessionId)}`, {
      method: 'DELETE',
      client: true,
    }),

  sendChatMessage: (payload) =>
    request('chat', { method: 'POST', body: payload, client: true }),

  listDocuments: () => request('documents', { admin: true }),
  getDocument: (documentId) =>
    request(`documents/${encodeURIComponent(documentId)}`, { admin: true }),
  uploadDocument: ({ file, name, category, publish_date, source_url }) => {
    const body = new FormData()
    body.append('file', file)
    body.append('name', name)
    body.append('category', category)
    body.append('publish_date', publish_date)
    if (source_url) body.append('source_url', source_url)
    return request('documents', { method: 'POST', body, admin: true })
  },
  updateDocument: (documentId, changes) =>
    request(`documents/${encodeURIComponent(documentId)}`, {
      method: 'PATCH',
      body: changes,
      admin: true,
    }),
  reindexDocument: (documentId) =>
    request(`documents/${encodeURIComponent(documentId)}/reindex`, {
      method: 'POST',
      admin: true,
    }),
  deleteDocument: (documentId) =>
    request(`documents/${encodeURIComponent(documentId)}`, {
      method: 'DELETE',
      admin: true,
    }),
}

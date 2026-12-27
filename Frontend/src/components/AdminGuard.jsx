import { useEffect, useState } from 'react'
import { ApiError, api } from '../services/api.js'

const ADMIN_STORAGE_KEY = 'campusrag-admin-key'

function AdminGuard({ children }) {
  const [hasAdminKey, setHasAdminKey] = useState(
    () => Boolean(window.sessionStorage.getItem(ADMIN_STORAGE_KEY)),
  )
  const [adminKey, setAdminKey] = useState('')
  const [error, setError] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)

  useEffect(() => {
    function clearUnauthorizedKey() {
      window.sessionStorage.removeItem(ADMIN_STORAGE_KEY)
      setHasAdminKey(false)
      setAdminKey('')
      setError('The admin key was rejected. Enter the key again.')
    }

    window.addEventListener('campusrag-admin-unauthorized', clearUnauthorizedKey)
    return () => {
      window.removeEventListener('campusrag-admin-unauthorized', clearUnauthorizedKey)
    }
  }, [])

  async function submitAdminKey(event) {
    event.preventDefault()
    if (!adminKey) return

    setError('')
    setIsSubmitting(true)
    window.sessionStorage.setItem(ADMIN_STORAGE_KEY, adminKey)

    try {
      await api.listDocuments()
      setAdminKey('')
      setHasAdminKey(true)
    } catch (requestError) {
      window.sessionStorage.removeItem(ADMIN_STORAGE_KEY)
      setHasAdminKey(false)
      setError(
        requestError instanceof ApiError
          ? requestError.status === 401
            ? 'The admin key was rejected. Enter the key again.'
            : requestError.message
          : 'Unable to verify the admin key.',
      )
    } finally {
      setIsSubmitting(false)
    }
  }

  function clearAdminKey() {
    window.sessionStorage.removeItem(ADMIN_STORAGE_KEY)
    setAdminKey('')
    setError('')
    setHasAdminKey(false)
  }

  if (!hasAdminKey) {
    return (
      <section className="placeholder-card">
        <h1>Admin access</h1>
        <p>Enter the admin key to continue. It is kept only for this browser session.</p>
        <form className="admin-key-form" onSubmit={submitAdminKey}>
          <label htmlFor="admin-key">Admin key</label>
          <input
            autoComplete="current-password"
            id="admin-key"
            onChange={(event) => setAdminKey(event.target.value)}
            required
            type="password"
            value={adminKey}
          />
          {error && <p className="error-message" role="alert">{error}</p>}
          <button className="button" disabled={isSubmitting} type="submit">
            {isSubmitting ? 'Checking...' : 'Continue'}
          </button>
        </form>
      </section>
    )
  }

  return (
    <div className="admin-content">
      <button className="text-button" onClick={clearAdminKey} type="button">
        Clear admin key
      </button>
      {children}
    </div>
  )
}

export default AdminGuard

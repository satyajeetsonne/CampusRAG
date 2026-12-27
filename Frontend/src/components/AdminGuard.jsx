import { useState } from 'react'

const ADMIN_STORAGE_KEY = 'campusrag-admin-key'

function AdminGuard({ children }) {
  const [hasAdminKey, setHasAdminKey] = useState(
    () => Boolean(window.sessionStorage.getItem(ADMIN_STORAGE_KEY)),
  )
  const [adminKey, setAdminKey] = useState('')

  function submitAdminKey(event) {
    event.preventDefault()
    if (!adminKey) return
    window.sessionStorage.setItem(ADMIN_STORAGE_KEY, adminKey)
    setHasAdminKey(true)
  }

  function clearAdminKey() {
    window.sessionStorage.removeItem(ADMIN_STORAGE_KEY)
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
          <button className="button" type="submit">Continue</button>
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

import { NavLink, Outlet } from 'react-router-dom'

function Layout({ backendError }) {
  return (
    <div className="app-shell">
      <header className="site-header">
        <NavLink className="brand" to="/">CampusRAG</NavLink>
        <nav aria-label="Main navigation" className="navigation">
          <NavLink end to="/">Chat</NavLink>
          <NavLink to="/admin/documents">Admin documents</NavLink>
        </nav>
      </header>
      {backendError && (
        <div className="health-banner" role="alert">
          Backend connection failed: {backendError}
        </div>
      )}
      <main className="page-content">
        <Outlet />
      </main>
    </div>
  )
}

export default Layout

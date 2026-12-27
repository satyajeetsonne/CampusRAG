import { Link } from 'react-router-dom'

function NotFoundPage() {
  return (
    <section className="placeholder-card">
      <h1>Page not found</h1>
      <p>The page you requested does not exist.</p>
      <Link className="button button-link" to="/">Return to chat</Link>
    </section>
  )
}

export default NotFoundPage

import { useParams } from 'react-router-dom'

function AdminDocumentDetailPage() {
  const { id } = useParams()

  return (
    <section className="placeholder-card">
      <p className="eyebrow">Administration</p>
      <h1>Document detail</h1>
      <p>Document details for <code>{id}</code> will be added in a later phase.</p>
    </section>
  )
}

export default AdminDocumentDetailPage

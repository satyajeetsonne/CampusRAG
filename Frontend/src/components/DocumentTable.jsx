import { Link } from 'react-router-dom'
import StatusBadge from './StatusBadge.jsx'

function formatDate(value) {
  if (!value) return 'Not set'
  return value
}

function DocumentTable({ documents }) {
  if (!documents.length) {
    return (
      <div className="empty-state">
        <h2>No documents</h2>
        <p>Upload a PDF to start building the document index.</p>
      </div>
    )
  }

  return (
    <div className="table-scroll" role="region" aria-label="Documents" tabIndex="0">
      <table className="document-table">
        <thead>
          <tr>
            <th>Name</th>
            <th>Category</th>
            <th>Publish date</th>
            <th>Status</th>
            <th>Chunks</th>
          </tr>
        </thead>
        <tbody>
          {documents.map((document) => (
            <tr key={document.document_id}>
              <td>
                <Link to={`/admin/documents/${document.document_id}`}>
                  {document.name}
                </Link>
              </td>
              <td>{document.category || 'Not set'}</td>
              <td>{formatDate(document.publish_date)}</td>
              <td><StatusBadge status={document.status} /></td>
              <td>{document.chunk_count}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export default DocumentTable

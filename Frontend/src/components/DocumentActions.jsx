import { useState } from 'react'
import { api, ApiError } from '../services/api.js'

function DocumentActions({ document, onChanged, onDeleted }) {
  const [confirmation, setConfirmation] = useState('')
  const [running, setRunning] = useState('')
  const [message, setMessage] = useState('')

  async function runAction(action, operation) {
    setRunning(action)
    setMessage('')
    try {
      const updated = await operation()
      setConfirmation('')
      setMessage(action === 'delete' ? 'Document deleted.' : 'Action completed.')
      if (action === 'delete') onDeleted()
      else onChanged(updated)
    } catch (error) {
      setMessage(
        error instanceof ApiError
          ? error.message
          : 'The action could not be completed.',
      )
    } finally {
      setRunning('')
    }
  }

  return (
    <div className="document-actions">
      <div className="action-buttons">
        <button
          className="secondary-button"
          disabled={Boolean(running)}
          onClick={() => runAction('reindex', () => api.reindexDocument(document.document_id))}
          type="button"
        >
          {running === 'reindex' ? 'Re-indexing...' : 'Re-index'}
        </button>
        {document.status === 'outdated' ? (
          <button
            className="secondary-button"
            disabled={Boolean(running)}
            onClick={() => runAction('active', () => api.updateDocument(document.document_id, { status: 'active' }))}
            type="button"
          >
            {running === 'active' ? 'Marking active...' : 'Mark active'}
          </button>
        ) : (
          <button
            className="secondary-button"
            disabled={Boolean(running)}
            onClick={() => setConfirmation('outdated')}
            type="button"
          >
            Mark outdated
          </button>
        )}
        <button
          className="danger-button"
          disabled={Boolean(running)}
          onClick={() => setConfirmation('delete')}
          type="button"
        >
          Delete
        </button>
      </div>

      {confirmation === 'outdated' && (
        <div className="confirmation-panel" role="alertdialog" aria-label="Confirm document outdated">
          <p>Mark <strong>{document.name}</strong> outdated?</p>
          <div>
            <button className="secondary-button" disabled={Boolean(running)} onClick={() => setConfirmation('')} type="button">Cancel</button>
            <button
              className="danger-button"
              disabled={Boolean(running)}
              onClick={() => runAction('outdated', () => api.updateDocument(document.document_id, { status: 'outdated' }))}
              type="button"
            >
              {running === 'outdated' ? 'Marking...' : 'Confirm outdated'}
            </button>
          </div>
        </div>
      )}

      {confirmation === 'delete' && (
        <div className="confirmation-panel" role="alertdialog" aria-label="Confirm document deletion">
          <p>Delete <strong>{document.name}</strong>? This cannot be undone.</p>
          <div>
            <button className="secondary-button" disabled={Boolean(running)} onClick={() => setConfirmation('')} type="button">Cancel</button>
            <button
              className="danger-button"
              disabled={Boolean(running)}
              onClick={() => runAction('delete', () => api.deleteDocument(document.document_id))}
              type="button"
            >
              {running === 'delete' ? 'Deleting...' : 'Confirm delete'}
            </button>
          </div>
        </div>
      )}

      {message && <p className="action-message" role="status">{message}</p>}
    </div>
  )
}

export default DocumentActions

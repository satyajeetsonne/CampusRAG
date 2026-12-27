import { useCallback, useEffect, useState } from 'react'
import DocumentTable from '../components/DocumentTable.jsx'
import UploadForm from '../components/UploadForm.jsx'
import { api, ApiError } from '../services/api.js'

function isWaiting(document) {
  return document.status === 'pending'
    || document.status === 'processing'
    || document.ingestion_status === 'pending'
    || document.ingestion_status === 'processing'
}

function AdminDocumentsPage() {
  const [documents, setDocuments] = useState([])
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState('')
  const [showUpload, setShowUpload] = useState(false)

  const loadDocuments = useCallback(async () => {
    try {
      const nextDocuments = await api.listDocuments()
      setDocuments(nextDocuments)
      setError('')
    } catch (requestError) {
      setError(
        requestError instanceof ApiError
          ? requestError.message
          : 'The documents could not be loaded.',
      )
    } finally {
      setIsLoading(false)
    }
  }, [])

  useEffect(() => {
    let isActive = true

    api.listDocuments()
      .then((nextDocuments) => {
        if (isActive) {
          setDocuments(nextDocuments)
          setError('')
        }
      })
      .catch((requestError) => {
        if (isActive) {
          setError(
            requestError instanceof ApiError
              ? requestError.message
              : 'The documents could not be loaded.',
          )
        }
      })
      .finally(() => {
        if (isActive) setIsLoading(false)
      })

    return () => {
      isActive = false
    }
  }, [])

  useEffect(() => {
    if (!documents.some(isWaiting)) return undefined

    const intervalId = window.setInterval(() => {
      loadDocuments()
    }, 3000)

    return () => window.clearInterval(intervalId)
  }, [documents, loadDocuments])

  function handleUploaded(document) {
    setDocuments((current) => {
      const existing = current.filter((item) => item.document_id !== document.document_id)
      return [document, ...existing]
    })
  }

  return (
    <section className="admin-page">
      <p className="eyebrow">Administration</p>
      <div className="admin-page-heading">
        <div>
          <h1>Documents</h1>
          <p>Upload PDFs, monitor ingestion and manage indexed documents.</p>
        </div>
        <button
          className="button"
          onClick={() => setShowUpload((current) => !current)}
          type="button"
        >
          {showUpload ? 'Close upload' : 'Upload document'}
        </button>
      </div>

      {showUpload && (
        <div className="panel upload-panel">
          <h2>Upload a PDF</h2>
          <UploadForm onUploaded={handleUploaded} />
        </div>
      )}

      {error && <p className="error-message" role="alert">{error}</p>}
      {isLoading ? (
        <div className="loading-state" role="status">Loading documents...</div>
      ) : (
        <div className="panel">
          <DocumentTable documents={documents} />
        </div>
      )}
    </section>
  )
}

export default AdminDocumentsPage

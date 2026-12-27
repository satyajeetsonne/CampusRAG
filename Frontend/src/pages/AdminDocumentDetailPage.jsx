import { useCallback, useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import DocumentActions from '../components/DocumentActions.jsx'
import StatusBadge from '../components/StatusBadge.jsx'
import { api, ApiError } from '../services/api.js'

function formatDateTime(value) {
  if (!value) return 'Not set'
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(new Date(value))
}

function formatDate(value) {
  return value || 'Not set'
}

function AdminDocumentDetailPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [document, setDocument] = useState(null)
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState('')

  const loadDocument = useCallback(async () => {
    try {
      const nextDocument = await api.getDocument(id)
      setDocument(nextDocument)
      setError('')
    } catch (requestError) {
      setError(
        requestError instanceof ApiError
          ? requestError.message
          : 'The document could not be loaded.',
      )
    } finally {
      setIsLoading(false)
    }
  }, [id])

  useEffect(() => {
    let isActive = true

    api.getDocument(id)
      .then((nextDocument) => {
        if (isActive) {
          setDocument(nextDocument)
          setError('')
        }
      })
      .catch((requestError) => {
        if (isActive) {
          setError(
            requestError instanceof ApiError
              ? requestError.message
              : 'The document could not be loaded.',
          )
        }
      })
      .finally(() => {
        if (isActive) setIsLoading(false)
      })

    return () => {
      isActive = false
    }
  }, [id])

  useEffect(() => {
    if (!document || (document.status !== 'pending' && document.status !== 'processing'
      && document.ingestion_status !== 'pending' && document.ingestion_status !== 'processing')) {
      return undefined
    }

    const intervalId = window.setInterval(() => {
      loadDocument()
    }, 3000)

    return () => window.clearInterval(intervalId)
  }, [document, loadDocument])

  function handleChanged(updated) {
    setDocument((current) => ({ ...current, ...updated }))
  }

  return (
    <section className="admin-page">
      <p className="eyebrow">Administration</p>
      <Link className="back-link" to="/admin/documents">Back to documents</Link>

      {isLoading ? (
        <div className="loading-state" role="status">Loading document...</div>
      ) : error ? (
        <p className="error-message" role="alert">{error}</p>
      ) : document ? (
        <>
          <div className="detail-heading">
            <div>
              <h1>{document.name}</h1>
              <StatusBadge status={document.status} />
            </div>
          </div>

          <div className="detail-grid">
            <section className="panel metadata-panel">
              <h2>Metadata</h2>
              <dl className="metadata-list">
                <div><dt>Document ID</dt><dd>{document.document_id}</dd></div>
                <div><dt>Category</dt><dd>{document.category || 'Not set'}</dd></div>
                <div><dt>Publish date</dt><dd>{formatDate(document.publish_date)}</dd></div>
                <div><dt>Source type</dt><dd>{document.source_type}</dd></div>
                <div><dt>Source URL</dt><dd>{document.source_url ? <a href={document.source_url} rel="noreferrer" target="_blank">{document.source_url}</a> : 'Not set'}</dd></div>
                <div><dt>Chunk count</dt><dd>{document.chunk_count}</dd></div>
                <div><dt>Created</dt><dd>{formatDateTime(document.created_at)}</dd></div>
              </dl>
            </section>

            <section className="panel ingestion-panel">
              <h2>Ingestion</h2>
              <div className="ingestion-summary">
                <span>Status</span>
                <StatusBadge status={document.ingestion_status || document.status} />
              </div>
              {document.error_message && (
                <div className="failed-ingestion" role="alert">
                  <strong>Ingestion error</strong>
                  <p>{document.error_message}</p>
                </div>
              )}

              <h3>Job history</h3>
              <div
                aria-label="Ingestion job history"
                className="job-history-scroll"
                role="region"
                tabIndex="0"
              >
                {document.ingestion_jobs?.length ? (
                  <div className="job-list">
                    {document.ingestion_jobs.map((job) => (
                      <article className="job-row" key={job.job_id}>
                        <div>
                          <StatusBadge status={job.status} />
                          <code>{job.job_id}</code>
                        </div>
                        <dl>
                          <div><dt>Created</dt><dd>{formatDateTime(job.created_at)}</dd></div>
                          <div><dt>Started</dt><dd>{formatDateTime(job.started_at)}</dd></div>
                          <div><dt>Finished</dt><dd>{formatDateTime(job.finished_at)}</dd></div>
                        </dl>
                        {job.error_message && <p className="job-error">{job.error_message}</p>}
                      </article>
                    ))}
                  </div>
                ) : (
                  <p className="muted">No ingestion jobs.</p>
                )}
              </div>
            </section>
          </div>

          <section className="panel">
            <h2>Actions</h2>
            <DocumentActions
              document={document}
              onChanged={handleChanged}
              onDeleted={() => navigate('/admin/documents', { replace: true })}
            />
          </section>
        </>
      ) : null}
    </section>
  )
}

export default AdminDocumentDetailPage

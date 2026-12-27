import { useState } from 'react'

function isSafeWebUrl(value) {
  return typeof value === 'string' &&
    (value.startsWith('http://') || value.startsWith('https://'))
}

function formatPublishDate(value) {
  if (!value) return ''
  const date = new Date(`${value}T00:00:00`)
  if (Number.isNaN(date.getTime())) return ''
  return new Intl.DateTimeFormat(undefined, {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
  }).format(date)
}

function SourceCard({ source }) {
  const [expanded, setExpanded] = useState(false)
  const documentName = source?.document_name?.trim() || 'College document'
  const page = source?.page
  const snippet = typeof source?.snippet === 'string' ? source.snippet : ''
  const firstLine = snippet.split(/\r?\n/)[0]?.trim() || ''
  const preview = firstLine.length > 120
    ? `${firstLine.slice(0, 120).trimEnd()}…`
    : firstLine
  const publishDate = formatPublishDate(source?.publish_date)
  const sourceUrl = isSafeWebUrl(source?.source_url) ? source.source_url : null

  return (
    <article className="source-card">
      <div className="source-card-heading">
        <h4>{documentName}</h4>
        {page !== null && page !== undefined && page !== '' && (
          <span>Page {page}</span>
        )}
      </div>

      {publishDate && (
        <p className="source-date">
          <span>Published</span> {publishDate}
        </p>
      )}

      {snippet && (
        <div className="source-snippet">
          <p>{expanded ? snippet : preview}</p>
          {(snippet !== preview) && (
            <button
              type="button"
              className="snippet-toggle"
              aria-expanded={expanded}
              onClick={() => setExpanded((current) => !current)}
            >
              {expanded ? 'Show less' : 'Show snippet'}
            </button>
          )}
        </div>
      )}

      {sourceUrl && (
        <a
          className="source-link"
          href={sourceUrl}
          target="_blank"
          rel="noopener noreferrer"
        >
          Open original document
          <span className="sr-only"> (opens in a new tab)</span>
        </a>
      )}
    </article>
  )
}

export default SourceCard

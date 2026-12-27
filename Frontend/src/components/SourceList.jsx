import SourceCard from './SourceCard.jsx'

function SourceList({ sources }) {
  if (!Array.isArray(sources) || sources.length === 0) return null

  return (
    <section className="source-list" aria-label="Sources">
      <h3>Sources</h3>
      {sources.map((source, index) => (
        <SourceCard
          key={source?.chunk_id || `${source?.document_id || 'source'}-${index}`}
          source={source}
        />
      ))}
    </section>
  )
}

export default SourceList

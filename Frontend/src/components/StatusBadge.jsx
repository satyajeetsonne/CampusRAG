function StatusBadge({ status }) {
  const normalized = status || 'unknown'

  return (
    <span className={`status-badge status-${normalized}`} role="status">
      {normalized}
    </span>
  )
}

export default StatusBadge

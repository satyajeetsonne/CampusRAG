function LoadingIndicator() {
  return (
    <div
      className="message-row assistant-row"
      role="status"
      aria-label="CampusRAG is preparing an answer"
    >
      <div className="message-bubble assistant-bubble loading-bubble" aria-hidden="true">
        <span className="loading-dot" />
        <span className="loading-dot" />
        <span className="loading-dot" />
      </div>
    </div>
  )
}

export default LoadingIndicator

function NoAnswerNotice({ content }) {
  return (
    <div className="no-answer-notice" role="status">
      <h3>Information not found</h3>
      <p>{content || 'I could not find enough information in the available college documents.'}</p>
      <p>
        Try rephrasing your question with a specific topic, or contact the
        college office for help.
      </p>
    </div>
  )
}

export default NoAnswerNotice

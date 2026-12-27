function MessageBubble({ message }) {
  const isStudent = message.role === 'user'

  return (
    <div className={`message-row ${isStudent ? 'student-row' : 'assistant-row'}`}>
      <div
        className={`message-bubble ${
          isStudent ? 'student-bubble' : 'assistant-bubble'
        }`}
      >
        {message.content}
      </div>
    </div>
  )
}

export default MessageBubble

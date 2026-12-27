import { useState } from 'react'

const QUESTION_MAX_LENGTH = 1000

function MessageInput({ onSend, disabled, isSending }) {
  const [question, setQuestion] = useState('')

  async function handleSend() {
    const trimmedQuestion = question.trim()
    if (!trimmedQuestion || disabled) return

    setQuestion('')
    const sent = await onSend(trimmedQuestion)
    if (!sent) setQuestion(trimmedQuestion)
  }

  function handleKeyDown(event) {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault()
      handleSend()
    }
  }

  const showCounter = question.length >= 900

  return (
    <div className="message-input-area">
      {showCounter && (
        <div className="character-counter" aria-live="polite">
          {question.length}/{QUESTION_MAX_LENGTH}
        </div>
      )}
      <div className="message-input-row">
        <textarea
          aria-label="Question"
          maxLength={QUESTION_MAX_LENGTH}
          placeholder="Type your question"
          rows={2}
          value={question}
          disabled={disabled}
          onChange={(event) => setQuestion(event.target.value)}
          onKeyDown={handleKeyDown}
        />
        <button
          className="send-button"
          type="button"
          disabled={disabled || !question.trim()}
          onClick={handleSend}
        >
          {isSending ? 'Sending…' : 'Send'}
        </button>
      </div>
    </div>
  )
}

export default MessageInput

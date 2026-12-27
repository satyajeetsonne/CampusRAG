import { useEffect, useRef } from 'react'
import LoadingIndicator from './LoadingIndicator.jsx'
import MessageBubble from './MessageBubble.jsx'
import SuggestedQuestions from './SuggestedQuestions.jsx'

function MessageList({ messages, isSending, isStarting, onSuggestedQuestion }) {
  const endRef = useRef(null)

  useEffect(() => {
    endRef.current?.scrollIntoView({ block: 'end', behavior: 'smooth' })
  }, [messages, isSending])

  return (
    <div className="message-list" role="log" aria-live="polite" aria-relevant="additions">
      {messages.length === 0 ? (
        <div className="chat-empty">
          <div>
            <h2>Welcome to CampusRAG</h2>
            <p>
              Ask about college schedules, policies, and academic documents.
              Answers are limited to the college information available here.
            </p>
            <SuggestedQuestions
              onSelect={onSuggestedQuestion}
              disabled={isSending || isStarting}
            />
          </div>
        </div>
      ) : (
        messages.map((message) => (
          <MessageBubble key={message.message_id} message={message} />
        ))
      )}
      {isSending && <LoadingIndicator />}
      <div ref={endRef} />
    </div>
  )
}

export default MessageList

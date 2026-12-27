import { useEffect, useRef } from 'react'
import MessageBubble from './MessageBubble.jsx'

function MessageList({ messages, isSending }) {
  const endRef = useRef(null)

  useEffect(() => {
    endRef.current?.scrollIntoView({ block: 'end', behavior: 'smooth' })
  }, [messages, isSending])

  return (
    <div className="message-list" role="log" aria-live="polite" aria-relevant="additions">
      {messages.length === 0 ? (
        <div className="chat-empty">
          <p>Ask a question about campus information.</p>
        </div>
      ) : (
        messages.map((message) => (
          <MessageBubble key={message.message_id} message={message} />
        ))
      )}
      {isSending && (
        <div className="message-row assistant-row" aria-label="Assistant is answering">
          <div className="message-bubble assistant-bubble loading-bubble">
            <span className="loading-dot" />
            <span className="loading-dot" />
            <span className="loading-dot" />
          </div>
        </div>
      )}
      <div ref={endRef} />
    </div>
  )
}

export default MessageList

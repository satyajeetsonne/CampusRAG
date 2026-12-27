import { useSession } from '../context/useSession.js'

function ChatPage() {
  const { sessionId, messages, sessionError, isStarting, startNewChat } =
    useSession()

  return (
    <section className="placeholder-card">
      <p className="eyebrow">Campus information assistant</p>
      <h1>Chat</h1>
      <p>The conversation interface will be added in a later phase.</p>
      <button
        className="button"
        disabled={isStarting}
        onClick={startNewChat}
        type="button"
      >
        {isStarting ? 'Starting…' : 'Start a new chat'}
      </button>
      {sessionId && (
        <p className="session-summary">
          Current session: <code>{sessionId}</code> · {messages.length} messages
        </p>
      )}
      {sessionError && <p className="error-message" role="alert">{sessionError}</p>}
    </section>
  )
}

export default ChatPage

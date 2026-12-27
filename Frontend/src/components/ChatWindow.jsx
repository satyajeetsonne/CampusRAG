import { useSession } from '../context/useSession.js'
import MessageList from './MessageList.jsx'
import MessageInput from './MessageInput.jsx'

function ChatWindow() {
  const {
    messages,
    sessionError,
    isStarting,
    isSending,
    chatError,
    startNewChat,
    sendMessage,
  } = useSession()

  return (
    <section className="chat-window" aria-label="CampusRAG chat">
      <header className="chat-header">
        <div>
          <p className="eyebrow">Campus information assistant</p>
          <h1>Chat</h1>
        </div>
        <button
          className="new-chat-button"
          disabled={isStarting}
          onClick={startNewChat}
          type="button"
        >
          {isStarting ? 'Starting…' : 'New chat'}
        </button>
      </header>

      {(sessionError || chatError) && (
        <p className="chat-error" role="alert">
          {sessionError || chatError}
        </p>
      )}

      <MessageList messages={messages} isSending={isSending} />
      <MessageInput
        onSend={sendMessage}
        disabled={isSending || isStarting}
        isSending={isSending}
      />
    </section>
  )
}

export default ChatWindow

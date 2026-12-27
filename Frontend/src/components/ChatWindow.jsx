import { useSession } from '../context/useSession.js'
import MessageList from './MessageList.jsx'
import MessageInput from './MessageInput.jsx'
import ErrorMessage from './ErrorMessage.jsx'

function ChatWindow() {
  const {
    messages,
    sessionError,
    isStarting,
    isSending,
    chatError,
    chatErrorCode,
    chatErrorStatus,
    lastQuestion,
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

      {sessionError && (
        <ErrorMessage
          error={{ code: 'SESSION_ERROR', status: 0 }}
          onRetry={startNewChat}
        />
      )}
      {chatError && (
        <ErrorMessage
          error={{ code: chatErrorCode, status: chatErrorStatus }}
          onRetry={
            lastQuestion
              ? () => sendMessage(lastQuestion)
              : undefined
          }
        />
      )}

      <MessageList
        messages={messages}
        isSending={isSending}
        isStarting={isStarting}
        onSuggestedQuestion={sendMessage}
      />
      <MessageInput
        onSend={sendMessage}
        disabled={isSending || isStarting}
        isSending={isSending}
      />
    </section>
  )
}

export default ChatWindow

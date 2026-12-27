import NoAnswerNotice from './NoAnswerNotice.jsx'
import SourceList from './SourceList.jsx'

function MessageBubble({ message }) {
  const isStudent = message.role === 'user'
  const answerFound = message.answer_found !== false

  return (
    <div className={`message-row ${isStudent ? 'student-row' : 'assistant-row'}`}>
      <div
        className={`message-bubble ${
          isStudent ? 'student-bubble' : 'assistant-bubble'
        }`}
      >
        {isStudent ? (
          message.content
        ) : answerFound ? (
          <>
            <div className="answer-text">{message.content}</div>
            <SourceList sources={message.sources} />
          </>
        ) : (
          <NoAnswerNotice content={message.content} />
        )}
      </div>
    </div>
  )
}

export default MessageBubble

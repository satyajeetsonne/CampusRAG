import { SUGGESTED_QUESTIONS } from '../utils/suggestedQuestions.js'

function SuggestedQuestions({ onSelect, disabled }) {
  return (
    <div className="suggested-questions">
      <p>Try asking</p>
      <div className="suggested-question-list" aria-label="Suggested questions">
        {SUGGESTED_QUESTIONS.map((question) => (
          <button
            key={question}
            type="button"
            disabled={disabled}
            onClick={() => onSelect(question)}
          >
            {question}
          </button>
        ))}
      </div>
    </div>
  )
}

export default SuggestedQuestions

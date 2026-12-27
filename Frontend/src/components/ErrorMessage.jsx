import { getFriendlyError } from '../utils/errorMessages.js'

function ErrorMessage({ error, onRetry, onDismiss }) {
  const friendlyError = getFriendlyError(error)

  return (
    <div className="chat-error" role="alert">
      <div>
        <strong>{friendlyError.title}</strong>
        <span>{friendlyError.message}</span>
      </div>
      <div className="chat-error-actions">
        {onRetry && (
          <button type="button" onClick={onRetry}>Retry</button>
        )}
        {onDismiss && (
          <button type="button" onClick={onDismiss}>Dismiss</button>
        )}
      </div>
    </div>
  )
}

export default ErrorMessage

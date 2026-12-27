import { useEffect, useState } from 'react'
import { SessionContext } from './SessionContext.js'
import { api } from '../services/api.js'

const SESSION_STORAGE_KEY = 'campusrag-session-id'

function readStoredSessionId() {
  return window.localStorage.getItem(SESSION_STORAGE_KEY)
}

function SessionProvider({ children }) {
  const [sessionId, setSessionId] = useState(readStoredSessionId)
  const [messages, setMessages] = useState([])
  const [sessionError, setSessionError] = useState('')
  const [isStarting, setIsStarting] = useState(false)

  useEffect(() => {
    if (sessionId) {
      window.localStorage.setItem(SESSION_STORAGE_KEY, sessionId)
    } else {
      window.localStorage.removeItem(SESSION_STORAGE_KEY)
    }
  }, [sessionId])

  useEffect(() => {
    if (!sessionId) return undefined

    let isCurrent = true
    api
      .getSessionMessages(sessionId)
      .then((history) => {
        if (isCurrent) {
          setMessages(history.messages)
          setSessionError('')
        }
      })
      .catch((error) => {
        if (isCurrent) setSessionError(error.message)
      })

    return () => {
      isCurrent = false
    }
  }, [sessionId])

  async function startNewChat() {
    setIsStarting(true)
    setSessionError('')
    try {
      const session = await api.createSession()
      setSessionId(session.session_id)
      setMessages([])
    } catch (error) {
      setSessionError(error.message)
    } finally {
      setIsStarting(false)
    }
  }

  return (
    <SessionContext.Provider
      value={{
        sessionId,
        messages,
        sessionError,
        isStarting,
        startNewChat,
      }}
    >
      {children}
    </SessionContext.Provider>
  )
}

export default SessionProvider

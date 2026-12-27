import { useEffect, useRef, useState } from 'react'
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
  const [isSending, setIsSending] = useState(false)
  const [chatError, setChatError] = useState('')
  const [chatErrorCode, setChatErrorCode] = useState('')
  const [chatErrorStatus, setChatErrorStatus] = useState(null)
  const [lastQuestion, setLastQuestion] = useState('')
  const initializedRef = useRef(false)
  const creationRef = useRef(null)
  const startingRef = useRef(false)
  const sendingRef = useRef(false)
  const recoveredSessionIdsRef = useRef(new Set())
  const conversationGenerationRef = useRef(0)

  useEffect(() => {
    if (sessionId) {
      window.localStorage.setItem(SESSION_STORAGE_KEY, sessionId)
    } else {
      window.localStorage.removeItem(SESSION_STORAGE_KEY)
    }
  }, [sessionId])

  async function createSession() {
    if (creationRef.current) return creationRef.current

    startingRef.current = true
    setIsStarting(true)
    setSessionError('')

    const creation = api
      .createSession()
      .then((session) => {
        conversationGenerationRef.current += 1
        setSessionId(session.session_id)
        setMessages([])
        setChatError('')
        setChatErrorCode('')
        setChatErrorStatus(null)
        setLastQuestion('')
        return session.session_id
      })
      .catch((error) => {
        setSessionError(error.message)
        return null
      })
      .finally(() => {
        creationRef.current = null
        startingRef.current = false
        setIsStarting(false)
      })

    creationRef.current = creation
    return creation
  }

  useEffect(() => {
    if (initializedRef.current) return
    initializedRef.current = true

    if (!sessionId) {
      createSession()
    }
  }, [sessionId])

  useEffect(() => {
    if (!sessionId) return undefined

    let isCurrent = true
    api
      .getSessionMessages(sessionId)
      .then((history) => {
        if (isCurrent) {
          setMessages(Array.isArray(history.messages) ? history.messages : [])
          setSessionError('')
        }
      })
      .catch((error) => {
        if (!isCurrent) return

        if (error.status === 404 && !recoveredSessionIdsRef.current.has(sessionId)) {
          recoveredSessionIdsRef.current.add(sessionId)
          window.localStorage.removeItem(SESSION_STORAGE_KEY)
          setSessionId(null)
          setMessages([])
          createSession()
        } else {
          setSessionError(error.message)
        }
      })

    return () => {
      isCurrent = false
    }
  }, [sessionId])

  async function startNewChat() {
    if (startingRef.current) return

    conversationGenerationRef.current += 1
    sendingRef.current = false
    setIsSending(false)
    setChatError('')
    setChatErrorCode('')
    setChatErrorStatus(null)
    setLastQuestion('')
    await createSession()
  }

  async function sendMessage(question) {
    const trimmedQuestion = question.trim()
    if (!sessionId || !trimmedQuestion || sendingRef.current) return false

    const generation = conversationGenerationRef.current
    const optimisticMessage = {
      message_id: `optimistic-${crypto.randomUUID()}`,
      session_id: sessionId,
      role: 'user',
      content: trimmedQuestion,
      answer_found: null,
      sources: [],
    }

    setMessages((current) => [...current, optimisticMessage])
    setChatError('')
    setChatErrorCode('')
    setChatErrorStatus(null)
    setLastQuestion(trimmedQuestion)
    sendingRef.current = true
    setIsSending(true)

    try {
      const response = await api.sendChatMessage({
        session_id: sessionId,
        question: trimmedQuestion,
      })

      if (generation === conversationGenerationRef.current) {
        setMessages((current) => [
          ...current,
          {
            message_id: response.message_id,
            session_id: response.session_id,
            role: 'assistant',
            content: response.answer,
            answer_found: response.answer_found,
            sources: Array.isArray(response.sources) ? response.sources : [],
          },
        ])
      }
      return true
    } catch (error) {
      if (generation === conversationGenerationRef.current) {
        setMessages((current) =>
          current.filter((message) => message.message_id !== optimisticMessage.message_id),
        )
        setChatError(error.message || 'Unable to send your question.')
        setChatErrorCode(error.code || '')
        setChatErrorStatus(error.status ?? null)
      }
      return false
    } finally {
      if (generation === conversationGenerationRef.current) {
        sendingRef.current = false
        setIsSending(false)
      }
    }
  }

  return (
    <SessionContext.Provider
      value={{
        sessionId,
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
      }}
    >
      {children}
    </SessionContext.Provider>
  )
}

export default SessionProvider

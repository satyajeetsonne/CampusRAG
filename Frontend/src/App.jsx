import { useEffect, useState } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'
import AdminGuard from './components/AdminGuard.jsx'
import Layout from './layouts/Layout.jsx'
import AdminDocumentDetailPage from './pages/AdminDocumentDetailPage.jsx'
import AdminDocumentsPage from './pages/AdminDocumentsPage.jsx'
import ChatPage from './pages/ChatPage.jsx'
import NotFoundPage from './pages/NotFoundPage.jsx'
import { api, ApiError } from './services/api.js'

function ApplicationRoutes() {
  const [backendError, setBackendError] = useState('')

  useEffect(() => {
    if (!import.meta.env.DEV) return

    let isMounted = true
    api.health().catch((error) => {
      if (isMounted) {
        setBackendError(
          error instanceof ApiError
            ? error.message
            : 'The backend is unreachable.',
        )
      }
    })

    return () => {
      isMounted = false
    }
  }, [])

  return (
    <Routes>
      <Route element={<Layout backendError={backendError} />}>
        <Route index element={<ChatPage />} />
        <Route
          path="/admin/documents"
          element={
            <AdminGuard>
              <AdminDocumentsPage />
            </AdminGuard>
          }
        />
        <Route
          path="/admin/documents/:id"
          element={
            <AdminGuard>
              <AdminDocumentDetailPage />
            </AdminGuard>
          }
        />
        <Route path="/not-found" element={<NotFoundPage />} />
        <Route path="*" element={<Navigate to="/not-found" replace />} />
      </Route>
    </Routes>
  )
}

function App() {
  return <ApplicationRoutes />
}

export default App

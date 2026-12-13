import { createContext, useContext, useEffect, useState } from 'react'
import { apiRequest } from '../../api/client.js'

const AuthContext = createContext(null)
const tokenKey = 'event-ticket-booking.access-token'

export function useAuth() {
  return useContext(AuthContext)
}

export default function AuthProvider({ children }) {
  const [token, setToken] = useState(() => sessionStorage.getItem(tokenKey))
  const [verification, setVerification] = useState(null)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    if (token) sessionStorage.setItem(tokenKey, token)
    else sessionStorage.removeItem(tokenKey)
  }, [token])

  useEffect(() => {
    if (!token) return
    const controller = new AbortController()

    apiRequest('/api/auth/me', { token, signal: controller.signal }).then(
      (user) => {
        if (!controller.signal.aborted) setVerification({ token, attempt, user })
      },
      (error) => {
        if (controller.signal.aborted) return
        if (error.status === 401) setToken((current) => current === token ? null : current)
        else setVerification({ token, attempt, error })
      },
    )
    return () => controller.abort()
  }, [token, attempt])

  const result = verification?.token === token && verification.attempt === attempt
    ? verification
    : null
  const user = result?.user ?? null
  const status = token ? (user ? 'authenticated' : result?.error ? 'error' : 'loading') : 'anonymous'

  function startSession(accessToken) {
    setVerification(null)
    setAttempt((current) => current + 1)
    setToken(accessToken)
  }

  async function authenticatedRequest(path, options) {
    try {
      return await apiRequest(path, { ...options, token })
    } catch (error) {
      if (error.status === 401) setToken((current) => current === token ? null : current)
      throw error
    }
  }

  return (
    <AuthContext.Provider value={{
      user,
      status,
      startSession,
      signOut: () => startSession(null),
      retry: () => setAttempt((current) => current + 1),
      authenticatedRequest,
    }}>
      {children}
    </AuthContext.Provider>
  )
}

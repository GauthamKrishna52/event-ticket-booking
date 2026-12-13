import { useEffect, useRef, useState } from 'react'
import { Link, Navigate, useLocation } from 'react-router-dom'
import { apiRequest } from '../../api/client.js'
import { useAuth } from './AuthProvider.jsx'
import './registration.css'

export default function LoginPage() {
  const { state } = useLocation()
  const { status, startSession } = useAuth()
  const request = useRef(null)
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => () => request.current?.abort(), [])

  if (status !== 'anonymous') {
    const from = state?.from
    const destination = ['/events', '/bookings', '/admin/events'].includes(from?.pathname)
      ? { pathname: from.pathname, search: from.search, hash: from.hash }
      : '/events'
    return <Navigate to={destination} replace />
  }

  async function signIn(event) {
    event.preventDefault()
    if (request.current) return
    const fields = new FormData(event.currentTarget)
    const controller = new AbortController()
    request.current = controller
    setError('')
    setPending(true)
    try {
      const session = await apiRequest('/api/auth/login', {
        method: 'POST',
        json: { email: fields.get('email').trim(), password: fields.get('password') },
        signal: controller.signal,
      })
      if (!session?.access_token) throw new Error('Missing access token')
      if (!controller.signal.aborted) startSession(session.access_token)
    } catch (failure) {
      if (controller.signal.aborted) return
      if (failure.status === 401) setError('The email or password is incorrect.')
      else if (failure.status === 422) setError('Check your email address and password.')
      else setError('Sign-in is unavailable right now. Please try again.')
    } finally {
      request.current = null
      if (!controller.signal.aborted) setPending(false)
    }
  }

  return (
    <section className="box-office login-office" aria-labelledby="login-title">
      <div className="admission-pass">
        <div className="ticket-stub" aria-hidden="true">
          <span>Box office</span>
          <strong>Admit<br /><i>one.</i></strong>
          <div className="stub-bars" />
        </div>
        <form className="ticket-form" onSubmit={signIn}>
          <h1 id="login-title">Sign in</h1>
          {state?.registered && <p role="status">Account created. You can now sign in.</p>}
          <label htmlFor="login-email">Email address</label>
          <input id="login-email" name="email" type="email" autoComplete="username" required />
          <label htmlFor="login-password">Password</label>
          <input id="login-password" name="password" type="password" autoComplete="current-password"
            maxLength={128} required />
          {error && <p role="alert">{error}</p>}
          <button type="submit" disabled={pending}>
            {pending ? 'Signing in…' : 'Sign in'} <span aria-hidden="true">↗</span>
          </button>
          <p>New here? <Link to="/register">Create an account</Link></p>
        </form>
      </div>
    </section>
  )
}

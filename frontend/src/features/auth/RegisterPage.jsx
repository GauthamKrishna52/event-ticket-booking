import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { apiRequest } from '../../api/client.js'
import './registration.css'

export default function RegisterPage() {
  const navigate = useNavigate()
  const request = useRef(null)
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')
  useEffect(() => () => request.current?.abort(), [])

  async function register(event) {
    event.preventDefault()
    if (request.current) return
    const fields = new FormData(event.currentTarget)
    const controller = new AbortController()
    request.current = controller
    setPending(true)
    setError('')
    try {
      await apiRequest('/api/auth/register', {
        method: 'POST',
        json: { email: fields.get('email').trim(), password: fields.get('password') },
        signal: controller.signal,
      })
      navigate('/login', { replace: true, state: { registered: true } })
    } catch (failure) {
      if (controller.signal.aborted) return
      if (failure.status === 409) setError('This email already has an account. Sign in below.')
      else if (failure.status === 422) setError('Check your email address and use a password of 8–128 characters.')
      else setError('We couldn’t confirm registration. Please try again.')
    } finally {
      request.current = null
      if (!controller.signal.aborted) setPending(false)
    }
  }

  return (
    <section className="box-office" aria-labelledby="register-title">
      <div className="admission-pass">
        <div className="ticket-stub" aria-hidden="true">
          <span>Box office</span>
          <strong>Admit<br /><i>one.</i></strong>
          <div className="stub-bars" />
        </div>
        <form className="ticket-form" onSubmit={register}>
          <h1 id="register-title">Create your account</h1>
          <label htmlFor="register-email">Email address</label>
          <input id="register-email" name="email" type="email" autoComplete="email" required />
          <label htmlFor="register-password">Password</label>
          <input id="register-password" name="password" type="password" autoComplete="new-password"
            minLength={8} maxLength={128} aria-describedby="password-hint" required />
          <small id="password-hint">Use 8–128 characters.</small>
          {error && <p role="alert">{error}</p>}
          <button disabled={pending}>{pending ? 'Creating account…' : 'Create account'} <span aria-hidden="true">↗</span></button>
          <p>Already have an account? <Link to="/login">Sign in</Link></p>
        </form>
      </div>
    </section>
  )
}

import { useState } from 'react'

export default function PasswordField({ registering = false }) {
  const [visible, setVisible] = useState(false)
  const id = registering ? 'register-password' : 'login-password'
  return (
    <>
      <label htmlFor={id}>Password</label>
      <div className="password-field">
        <input id={id} name="password" type={visible ? 'text' : 'password'}
          autoComplete={registering ? 'new-password' : 'current-password'}
          minLength={registering ? 8 : undefined} maxLength={128}
          aria-describedby={registering ? 'password-hint' : undefined} required />
        <button type="button" aria-controls={id} onClick={() => setVisible(!visible)}>
          {visible ? 'Hide' : 'Show'}
        </button>
      </div>
      {registering && <small id="password-hint">Use 8–128 characters.</small>}
    </>
  )
}

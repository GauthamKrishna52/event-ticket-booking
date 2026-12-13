import { useLocation } from 'react-router-dom'

export default function LoginPage() {
  const { state } = useLocation()
  return (
    <>
      <h1 className="text-3xl font-semibold">Sign in</h1>
      {state?.registered && <p role="status">Account created. You can now sign in.</p>}
      <a className="mt-4 inline-block underline" href="/register">Create an account</a>
    </>
  )
}

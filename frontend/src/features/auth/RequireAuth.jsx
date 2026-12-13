import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from './AuthProvider.jsx'

export default function RequireAuth({ admin = false }) {
  const { status, user, retry, signOut } = useAuth()
  const location = useLocation()

  if (status === 'loading') return <p role="status">Checking your session…</p>
  if (status === 'error') {
    return (
      <>
        <p role="alert">Could not verify your session.</p>
        <div className="mt-4 flex gap-4">
          <button className="underline" onClick={retry}>Retry</button>
          <button className="underline" onClick={signOut}>Sign out</button>
        </div>
      </>
    )
  }
  if (status === 'anonymous') {
    return <Navigate to="/login" replace state={{ from: location }} />
  }
  if (admin && user.role !== 'admin') {
    return <h1 className="text-3xl font-semibold">Admin access required</h1>
  }
  return <Outlet />
}

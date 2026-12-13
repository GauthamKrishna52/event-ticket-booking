import { Link, NavLink, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from '../features/auth/AuthProvider.jsx'

export default function AppLayout() {
  const { status, user, signOut } = useAuth()
  const { pathname } = useLocation()
  const registering = pathname === '/register'

  return (
    <>
      <header className="site-header">
        <nav aria-label="Main navigation" className="site-nav">
          <Link className="wordmark" to="/"><i aria-hidden="true" />Event Ticket Booking</Link>
          {user && (
            <>
              <div className="nav-links">
                <NavLink to="/events">Events</NavLink>
                <NavLink to="/bookings">My bookings</NavLink>
                {user.role === 'admin' && <NavLink to="/admin/events">Manage events</NavLink>}
              </div>
              <button className="nav-action" onClick={signOut}>Sign out</button>
            </>
          )}
          {status === 'anonymous' && (
            <Link className="nav-action" to={registering ? '/login' : '/register'}>
              {registering ? 'Sign in' : 'Register'}
            </Link>
          )}
        </nav>
      </header>
      <main className="site-main"><Outlet /></main>
    </>
  )
}

import { Link, NavLink, Outlet } from 'react-router-dom'
import { useAuth } from '../features/auth/AuthProvider.jsx'

export default function AppLayout() {
  const { status, user, signOut } = useAuth()
  const links = []

  if (user) {
    links.push(['/events', 'Events'], ['/bookings', 'My bookings'])
    if (user.role === 'admin') links.push(['/admin/events', 'Manage events'])
  }
  if (status === 'anonymous') links.push(['/login', 'Sign in'])

  return (
    <>
      <header className="site-header">
        <nav
          aria-label="Main navigation"
          className="site-nav"
        >
          <Link className="wordmark" to="/"><i aria-hidden="true" />Event Ticket Booking</Link>
          {links.map(([href, label]) => (
            <NavLink key={href} className="nav-action" to={href}>{label}</NavLink>
          ))}
          {user && <button className="nav-action" onClick={signOut}>Sign out</button>}
        </nav>
      </header>
      <main className="site-main"><Outlet /></main>
    </>
  )
}

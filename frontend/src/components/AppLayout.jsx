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

  const navigationClass = 'text-sm text-slate-600 hover:text-slate-950 aria-[current=page]:font-semibold'

  return (
    <>
      <header className="border-b border-slate-200">
        <nav
          aria-label="Main navigation"
          className="mx-auto flex max-w-5xl flex-wrap items-center gap-x-6 gap-y-3 px-6 py-4"
        >
          <Link className="font-semibold" to="/">Event Ticket Booking</Link>
          {links.map(([href, label]) => (
            <NavLink key={href} className={navigationClass} to={href}>{label}</NavLink>
          ))}
          {user && <button className={navigationClass} onClick={signOut}>Sign out</button>}
        </nav>
      </header>
      <main className="mx-auto max-w-5xl px-6 py-12"><Outlet /></main>
    </>
  )
}

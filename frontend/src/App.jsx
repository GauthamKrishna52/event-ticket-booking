import AppLayout from './components/AppLayout.jsx'
import AdminEventsPage from './features/admin/AdminEventsPage.jsx'
import LoginPage from './features/auth/LoginPage.jsx'
import RegisterPage from './features/auth/RegisterPage.jsx'
import BookingsPage from './features/bookings/BookingsPage.jsx'
import EventsPage from './features/events/EventsPage.jsx'

const routes = new Map([
  ['/events', EventsPage],
  ['/bookings', BookingsPage],
  ['/admin/events', AdminEventsPage],
  ['/login', LoginPage],
  ['/register', RegisterPage],
])

function NotFoundPage() {
  return (
    <>
      <h1 className="text-3xl font-semibold">Page not found</h1>
      <a className="mt-4 inline-block underline" href="/events">Browse events</a>
    </>
  )
}

export default function App() {
  const path = window.location.pathname.replace(/\/+$/, '')
  const pathname = path || '/events'
  const Page = routes.get(pathname) ?? NotFoundPage

  return (
    <AppLayout pathname={pathname}>
      <Page />
    </AppLayout>
  )
}

import { Link, Navigate, Route, Routes } from 'react-router-dom'
import AppLayout from './components/AppLayout.jsx'
import AdminEventsPage from './features/admin/AdminEventsPage.jsx'
import LoginPage from './features/auth/LoginPage.jsx'
import RegisterPage from './features/auth/RegisterPage.jsx'
import RequireAuth from './features/auth/RequireAuth.jsx'
import BookingsPage from './features/bookings/BookingsPage.jsx'
import EventsPage from './features/events/EventsPage.jsx'

function NotFoundPage() {
  return (
    <>
      <h1 className="text-3xl font-semibold">Page not found</h1>
      <Link className="mt-4 inline-block underline" to="/events">Browse events</Link>
    </>
  )
}

export default function App() {
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route index element={<Navigate to="/events" replace />} />
        <Route path="login" element={<LoginPage />} />
        <Route path="register" element={<RegisterPage />} />
        <Route element={<RequireAuth />}>
          <Route path="events" element={<EventsPage />} />
          <Route path="bookings" element={<BookingsPage />} />
        </Route>
        <Route element={<RequireAuth admin />}>
          <Route path="admin/events" element={<AdminEventsPage />} />
        </Route>
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  )
}

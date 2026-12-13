import { Link } from 'react-router-dom'
import TicketPage from '../TicketPage.jsx'
import useTicketPage from '../useTicketPage.js'
import { canCancel, formatDate } from '../ticketing.js'

async function loadBookings(request, signal) {
  const bookings = await request('/api/bookings/me', { signal })
  if (!bookings.length) return []
  const events = await request('/api/events/search', { signal })
  const byId = new Map(events.map(event => [event.id, event]))
  return bookings.map(booking => ({ ...booking, event: byId.get(booking.event_id) }))
}

export default function BookingsPage() {
  const page = useTicketPage(loadBookings)
  function cancel(booking) {
    if (!canCancel(booking.status, booking.event, Date.now())) return
    if (window.confirm('Cancel all ' + booking.tickets + ' ticket(s) for ' + booking.event.name + '?')) {
      page.submit('/api/bookings/' + booking.id + '/cancel', undefined,
        () => 'Booking #' + booking.id + ' cancelled.')
    }
  }
  return (
    <TicketPage title="My bookings" page={page}>
      {page.data?.map(booking => (
        <article key={booking.id} className="desk-ticket">
          <div>
            <small>Booking #{booking.id} · {booking.status}</small>
            <h2>{booking.event?.name ?? 'Event #' + booking.event_id}</h2>
            {booking.event && <p>{formatDate(booking.event.starts_at)} · {booking.event.venue}</p>}
            <p>Booked {formatDate(booking.booked_at)}</p>
          </div>
          <div className="desk-stub">
            <strong>{booking.tickets} {booking.tickets === 1 ? 'ticket' : 'tickets'}</strong>
            <p>Total {booking.total_price}</p>
            {canCancel(booking.status, booking.event, page.now) &&
              <button disabled={page.busy} onClick={() => cancel(booking)}>Cancel booking</button>}
          </div>
        </article>
      ))}
      {!page.data?.length && <p>You haven’t booked any tickets yet.</p>}
      <Link to="/events">Browse events →</Link>
    </TicketPage>
  )
}

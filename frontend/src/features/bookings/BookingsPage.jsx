import { useState } from 'react'
import EventDetails from '../EventDetails.jsx'
import TicketDialog from '../TicketDialog.jsx'
import { Link } from 'react-router-dom'
import TicketPage from '../TicketPage.jsx'
import useTicketPage from '../useTicketPage.js'
import { canCancel, formatDate, isTicketTorn, priceLabel } from '../ticketing.js'

async function loadBookings(request, signal) {
  const bookings = await request('/api/bookings/me', { signal })
  if (!bookings.length) return []
  const events = await request('/api/events/search', { signal })
  const byId = new Map(events.map(event => [event.id, event]))
  return bookings.map(booking => ({ ...booking, event: byId.get(booking.event_id) }))
}

function BookingTicket({ booking, now, busy, onCancel }) {
  const { event, status, tickets } = booking
  const torn = isTicketTorn(status, event, now)

  return (
    <article className={torn ? 'desk-ticket torn' : 'desk-ticket'}>
      <div className="ticket-body">
        {event ? (
          <EventDetails event={event}>
            <p className="receipt">Booking #{booking.id} · Booked {formatDate(booking.booked_at)}</p>
          </EventDetails>
        ) : <div className="missing-event">Booking #{booking.id} · Event #{booking.event_id}</div>}
      </div>
      <div className="desk-stub">
        <div>
          {torn && <span className="start-stamp">Event started</span>}
          <span className="booking-status" data-status={status}>{status}</span>
          <small>{tickets} {tickets === 1 ? 'ticket' : 'tickets'} · {priceLabel(booking.total_price)}</small>
        </div>
        {canCancel(status, event, now) && (
          <button className="secondary" disabled={busy} onClick={onCancel}>Cancel booking</button>
        )}
      </div>
    </article>
  )
}

export default function BookingsPage() {
  const page = useTicketPage(loadBookings)
  const [selected, setSelected] = useState(null)
  async function cancel() {
    if (!canCancel(selected.status, selected.event, Date.now())) return
    await page.submit('/api/bookings/' + selected.id + '/cancel', undefined,
      () => 'Booking #' + selected.id + ' cancelled.')
    setSelected(null)
  }
  return (
    <TicketPage title="My bookings" page={page}>
      {page.data?.map(booking => (
        <BookingTicket key={booking.id} booking={booking} now={page.now}
          busy={page.busy} onCancel={() => setSelected(booking)} />
      ))}
      {!page.data?.length && <p>You haven’t booked any tickets yet.</p>}
      {selected && (
        <TicketDialog destructive title="Cancel booking?" event={selected.event} onClose={() => setSelected(null)}
          busy={page.busy} onConfirm={cancel} confirmLabel="Confirm cancellation"
          disabled={!canCancel(selected.status, selected.event, page.now)}>
          <p>Booking #{selected.id} · {selected.tickets} {selected.tickets === 1 ? 'ticket' : 'tickets'} · Total {priceLabel(selected.total_price)}</p>
          <p>{canCancel(selected.status, selected.event, page.now)
            ? 'This will release all seats in this booking.' : 'Cancellation is closed.'}</p>
        </TicketDialog>
      )}
      <Link to="/events">Browse events →</Link>
    </TicketPage>
  )
}

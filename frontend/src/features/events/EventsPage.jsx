import { useState } from 'react'
import { Link } from 'react-router-dom'
import TicketPage from '../TicketPage.jsx'
import useTicketPage from '../useTicketPage.js'
import { canBook, formatDate, matchesFilters } from '../ticketing.js'

const loadEvents = (request, signal) => request('/api/events', { signal })

function EventTicket({ event, page }) {
  const [quantity, setQuantity] = useState('1')
  const available = canBook(event, page.now)
  const started = Date.parse(event.starts_at) <= page.now
  const valid = Number.isInteger(Number(quantity)) && Number(quantity) >= 1 && Number(quantity) <= event.available_seats
  function book(e) {
    e.preventDefault()
    if (!valid || !canBook(event, Date.now())) return
    page.submit('/api/events/' + event.id + '/book', { tickets: Number(quantity) },
      booking => 'Booking #' + booking.id + ' confirmed for ' + event.name + '.')
  }
  return (
    <article className="desk-ticket event-listing">
      <div className="date-tile" aria-hidden="true">
        <span>{new Date(event.starts_at).toLocaleString(undefined, { month: 'short' })}</span>
        <strong>{new Date(event.starts_at).getDate()}</strong>
      </div>
      <div>
        <small>{event.category} · {event.code}</small>
        <h2>{event.name}</h2>
        <p>{formatDate(event.starts_at)} · {event.venue}</p>
        <p>{event.ticket_price} per ticket · {event.available_seats} seats left</p>
      </div>
      <form onSubmit={book} className="desk-stub">
        <label>Tickets<input type="number" required min="1" max={event.available_seats} step="1" value={quantity}
          disabled={!available || page.busy} onChange={e => setQuantity(e.target.value)} /></label>
        {available && valid && <p>Total {((Number(event.ticket_price) * Number(quantity))).toFixed(2)}</p>}
        <button disabled={!available || !valid || page.busy}>{started ? 'Event started' : available ? 'Book tickets' : 'Sold out'}</button>
      </form>
    </article>
  )
}

export default function EventsPage() {
  const page = useTicketPage(loadEvents)
  const [filters, setFilters] = useState({})
  const [filtersOpen, setFiltersOpen] = useState(false)
  const count = Object.entries(filters).filter(([key, value]) => key !== 'query' && value).length
  const events = page.data || []
  const visible = events.filter(event => matchesFilters(event, filters))
  function field(name) {
    return { value: filters[name] || '', onChange: e => setFilters({ ...filters, [name]: e.target.value }) }
  }
  return (
    <TicketPage title="Upcoming events" page={page}>
      <div className="search-tools">
        <input type="search" aria-label="Search by event, venue, category or code"
          placeholder="Search by event, venue, category or code" {...field('query')} />
        <button aria-expanded={filtersOpen} aria-controls="event-filters"
          onClick={() => setFiltersOpen(!filtersOpen)}>Filters{count > 0 && ` (${count})`}</button>
      </div>
      <div id="event-filters" hidden={!filtersOpen} className="desk-filters">
        <label>Category<select {...field('category')}><option value="">All categories</option>
          {[...new Set(events.map(event => event.category))].sort().map(category =>
            <option key={category}>{category}</option>)}</select></label>
        <label>From date<input type="date" {...field('from')} /></label>
        <label>To date<input type="date" min={filters.from} {...field('to')} /></label>
        <label>Minimum price<input type="number" min="0" step=".01" {...field('min')} /></label>
        <label>Maximum price<input type="number" min={filters.min || 0} step=".01" {...field('max')} /></label>
        <button onClick={() => setFilters({ query: filters.query })}>Clear filters</button>
      </div>
      {visible.map(event => <EventTicket key={event.id} event={event} page={page} />)}
      {!visible.length && <p>{events.length ? 'No events match these filters.' : 'No upcoming events yet.'}</p>}
      <Link to="/bookings">View my bookings →</Link>
    </TicketPage>
  )
}

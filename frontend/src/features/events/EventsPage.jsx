import { useState } from 'react'
import EventDetails from '../EventDetails.jsx'
import TicketDialog from '../TicketDialog.jsx'
import TicketPage from '../TicketPage.jsx'
import useTicketPage from '../useTicketPage.js'
import { canBook, matchesFilters, priceLabel } from '../ticketing.js'

const loadEvents = (request, signal) => request('/api/events', { signal })

function BookingDialog({ event, page, onClose }) {
  const [quantity, setQuantity] = useState('1')
  const tickets = Number(quantity)
  const valid = Number.isInteger(tickets) && tickets >= 1 && tickets <= event.available_seats
  const available = canBook(event, page.now)

  async function book() {
    if (!valid || !canBook(event, Date.now())) return
    await page.submit('/api/events/' + event.id + '/book', { tickets },
      booking => 'Booking #' + booking.id + ' confirmed for ' + event.name + '.')
    onClose()
  }

  return (
    <TicketDialog title="Review booking" event={event} busy={page.busy} onClose={onClose}
      onConfirm={book} confirmLabel="Confirm booking" disabled={!available || !valid}>
      <div className="quantity-row">
        <div>
          <label htmlFor="tickets">Number of tickets</label>
          <small>{event.available_seats} available</small>
        </div>
        <div className="stepper">
          <button type="button" aria-label="Remove one ticket" disabled={page.busy || tickets <= 1}
            onClick={() => setQuantity(String(Math.max(1, Math.ceil(tickets) - 1)))}>−</button>
          <input id="tickets" type="number" inputMode="numeric" required min="1" max={event.available_seats}
            step="1" disabled={page.busy} value={quantity} onChange={e => setQuantity(e.target.value)} />
          <button type="button" aria-label="Add one ticket" disabled={page.busy || tickets >= event.available_seats}
            onClick={() => setQuantity(String(Math.max(1, Math.floor(tickets) + 1)))}>+</button>
        </div>
      </div>
      <output aria-live="polite">
        {!available ? 'Booking is closed.' : valid ? (
          <span className="total">
            <span>{tickets} {tickets === 1 ? 'ticket' : 'tickets'} × {priceLabel(event.ticket_price)}</span>
            <strong>{Number(event.ticket_price) ? `Total ${priceLabel(event.ticket_price, tickets)}` : 'Free admission'}</strong>
          </span>
        ) : 'Choose a whole number from 1 to ' + event.available_seats + '.'}
      </output>
    </TicketDialog>
  )
}

export default function EventsPage() {
  const page = useTicketPage(loadEvents)
  const [selected, setSelected] = useState(null)
  const [filters, setFilters] = useState({})
  const [filtersOpen, setFiltersOpen] = useState(false)
  const [sort, setSort] = useState('soonest')
  const count = Object.entries(filters).filter(([key, value]) => key !== 'query' && value).length
  const events = page.data || []
  const visible = events.filter(event => matchesFilters(event, filters))
  if (sort === 'price') visible.sort((a, b) => Number(a.ticket_price) - Number(b.ticket_price))
  if (sort === 'seats') visible.sort((a, b) => b.available_seats - a.available_seats)

  let issue = ''
  if (filters.from && filters.to && filters.from > filters.to) issue = 'Choose an end date on or after the start date.'
  if (filters.min && filters.max && Number(filters.min) > Number(filters.max)) issue = 'Maximum price must be at least the minimum price.'
  if (Number(filters.min) < 0 || Number(filters.max) < 0) issue = 'Prices must be zero or more.'

  function field(name) {
    return { value: filters[name] || '', onChange: e => setFilters({ ...filters, [name]: e.target.value }) }
  }

  return (
    <TicketPage title="Upcoming events" page={page}>
      <div className="search-tools">
        <div className="search-box">
          <input type="search" aria-label="Search by event, venue, category or code"
            placeholder="Search events, venues or codes" {...field('query')} />
        </div>
        <button aria-expanded={filtersOpen} aria-controls="event-filters"
          onClick={() => setFiltersOpen(!filtersOpen)}>
          Filters{count > 0 && ` (${count})`} <span aria-hidden="true" className="chevron" />
        </button>
      </div>
      <div id="event-filters" hidden={!filtersOpen} className="desk-filters">
        <label>Category<select {...field('category')}><option value="">All categories</option>
          {[...new Set(events.map(event => event.category))].sort().map(category =>
            <option key={category}>{category}</option>)}</select></label>
        <label>From date<input type="date" {...field('from')} /></label>
        <label>To date<input type="date" min={filters.from} {...field('to')} /></label>
        <label>Minimum price<input type="number" min="0" step=".01" {...field('min')} /></label>
        <label>Maximum price<input type="number" min={filters.min || 0} step=".01" {...field('max')} /></label>
        <button className="secondary" onClick={() => setFilters({ query: filters.query })}>Clear filters</button>
      </div>
      {issue && <p role="alert">{issue}</p>}
      <div className="results-row">
        <span role="status">{visible.length} {visible.length === 1 ? 'event' : 'events'}</span>
        <select aria-label="Sort events" value={sort} onChange={e => setSort(e.target.value)}>
          <option value="soonest">Soonest first</option>
          <option value="price">Lowest price</option>
          <option value="seats">Most seats</option>
        </select>
      </div>
      {visible.map(event => (
        <article key={event.id} className="desk-ticket">
          <EventDetails event={event} />
          <div className="desk-stub">
            <div>
              <strong>{priceLabel(event.ticket_price)}</strong>
              {Number(event.ticket_price) > 0 && <span className="price-unit"> / ticket</span>}
              <small>{event.available_seats} {event.available_seats === 1 ? 'seat' : 'seats'} left</small>
            </div>
            <button className="primary" disabled={!canBook(event, page.now) || page.busy}
              aria-haspopup="dialog" onClick={() => setSelected(event)}>
              {Date.parse(event.starts_at) <= page.now ? 'Event started' : event.available_seats ? 'Book tickets' : 'Sold out'}
            </button>
          </div>
        </article>
      ))}
      {!visible.length && (
        <div className="empty-list">
          {events.length ? <>No matching events <button onClick={() => setFilters({})}>Reset search</button></>
            : 'No upcoming events yet.'}
        </div>
      )}
      {selected && <BookingDialog event={selected} page={page} onClose={() => setSelected(null)} />}
    </TicketPage>
  )
}

import { eventPayload, localStart } from './eventFields.js'

export default function EventForm({ event, busy, onSave, onClose }) {
  function submit(e) {
    e.preventDefault()
    onSave(eventPayload(new FormData(e.currentTarget), event))
  }

  return (
    <form onSubmit={submit} className="admin-form">
      <h2>{event ? 'Edit event' : 'Create event'}</h2>
      <fieldset disabled={busy} className="desk-filters">
        {[
          ['name', 'Event name', 200], ['code', 'Event code', 50],
          ['venue', 'Venue', 200], ['category', 'Category', 100],
        ].map(([key, label, limit]) => (
          <label key={key}>{label}
            <input name={key} defaultValue={event?.[key]} maxLength={limit} pattern={'.*\\S.*'} required />
          </label>
        ))}
        <label>Starts at (local time)
          <input type="datetime-local" name="starts_at" defaultValue={event && localStart(event.starts_at)} required />
        </label>
        <label>Ticket price
          <input type="number" name="ticket_price" min="0" max="9999999999.99" step=".01"
            defaultValue={event?.ticket_price} required />
        </label>
        {!event && <label>Available seats
          <input type="number" name="available_seats" min="0" max="2147483647" step="1" required />
        </label>}
        <div className="editor-actions">
          <button type="button" className="secondary" onClick={onClose}>Cancel</button>
          <button type="submit" className="primary">{busy ? 'Saving…' : event ? 'Save changes' : 'Create event'}</button>
        </div>
      </fieldset>
    </form>
  )
}

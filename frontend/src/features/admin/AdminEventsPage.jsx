import { useState } from 'react'
import TicketPage from '../TicketPage.jsx'
import { formatDate } from '../ticketing.js'
import useTicketPage from '../useTicketPage.js'
import EventForm from './EventForm.jsx'

const loadEvents = (request, signal) => request('/api/events/search', { signal })

export default function AdminEventsPage() {
  const page = useTicketPage(loadEvents)
  const [editor, setEditor] = useState(null)
  const close = () => setEditor(null)

  function save(payload) {
    const original = editor.event
    if (!Object.keys(payload).length) {
      close()
      return
    }
    const path = original ? '/api/events/' + original.id : '/api/events'
    page.submit(path, payload, saved => {
      close()
      return saved.name + (original ? ' updated.' : ' created.')
    }, original ? 'PUT' : 'POST')
  }

  function addSeats(e, event) {
    e.preventDefault()
    const seats = Number(new FormData(e.currentTarget).get('seats'))
    page.submit('/api/events/' + event.id + '/add-seats', { seats },
      saved => saved.name + ' now has ' + saved.available_seats + ' seats available.')
  }

  function remove(event) {
    if (window.confirm('Permanently delete “' + event.name + '” (' + event.code + ')?')) {
      page.submit('/api/events/' + event.id, undefined, () => event.name + ' deleted.', 'DELETE')
    }
  }

  return (
    <TicketPage title="Manage events" page={page}>
      {editor ? <EventForm key={editor.event?.id ?? 'create'} event={editor.event}
        busy={page.busy} onSave={save} onClose={close} /> : (
        <>
          <button className="justify-self-start" disabled={page.busy} onClick={() => setEditor({})}>Create event</button>
          {!page.data?.length && <p>No events yet.</p>}
          {page.data?.map(event => (
            <article key={event.id} className="desk-ticket">
              <div>
                <small>{event.category} · {event.code}</small>
                <h2>{event.name}</h2>
                <p>{formatDate(event.starts_at)} · {event.venue}</p>
                <p>{event.ticket_price} per ticket · {event.available_seats} seats available</p>
                <div className="mt-4 flex flex-wrap gap-3">
                  <button disabled={page.busy} onClick={() => setEditor({ event })}>Edit event</button>
                  <button disabled={page.busy} onClick={() => remove(event)}>Delete event</button>
                </div>
              </div>
              <form className="desk-stub" onSubmit={e => addSeats(e, event)}>
                <label>Additional seats<input type="number" name="seats" min="1"
                  max="2147483647" step="1" disabled={page.busy} required /></label>
                <button disabled={page.busy}>Add seats</button>
              </form>
            </article>
          ))}
        </>
      )}
    </TicketPage>
  )
}

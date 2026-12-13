import EventDetails from '../EventDetails.jsx'
import TicketDialog from '../TicketDialog.jsx'
import { useState } from 'react'
import TicketPage from '../TicketPage.jsx'
import { priceLabel } from '../ticketing.js'
import useTicketPage from '../useTicketPage.js'
import EventForm from './EventForm.jsx'

const loadEvents = (request, signal) => request('/api/events/search', { signal })

export default function AdminEventsPage() {
  const page = useTicketPage(loadEvents)
  const [action, setAction] = useState(null)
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

  async function confirmAction(e) {
    const { event, type } = action
    if (type === 'delete') {
      await page.submit('/api/events/' + event.id, undefined, () => event.name + ' deleted.', 'DELETE')
      setAction(null)
      return
    }
    const seats = Number(new FormData(e.currentTarget).get('seats'))
    await page.submit('/api/events/' + event.id + '/add-seats', { seats },
      saved => saved.name + ' now has ' + saved.available_seats + ' seats available.')
    setAction(null)
  }

  return (
    <TicketPage title="Manage events" page={page} action={!editor && page.data &&
      <button className="primary" disabled={page.busy} onClick={() => setEditor({})}>+ Create event</button>
    }>
      {editor ? <EventForm key={editor.event?.id ?? 'create'} event={editor.event}
        busy={page.busy} onSave={save} onClose={close} /> : (
        <>
          {!page.data?.length && <p>No events yet.</p>}
          {page.data?.map(event => (
            <article key={event.id} className="desk-ticket">
              <EventDetails event={event}>
                <div className="admin-actions">
                  <button disabled={page.busy} onClick={() => setEditor({ event })}>Edit event</button>
                  <button className="delete-link" disabled={page.busy} onClick={() => setAction({ type: 'delete', event })}>Delete event</button>
                </div>
              </EventDetails>
              <div className="desk-stub">
                <div>
                  <strong>{priceLabel(event.ticket_price)}</strong>
                  <small>{event.available_seats} available</small>
                </div>
                <button className="secondary" disabled={page.busy} onClick={() => setAction({ type: 'add', event })}>Add seats</button>
              </div>
            </article>
          ))}
          {action && (
            <TicketDialog destructive={action.type === 'delete'} title={action.type === 'delete' ? 'Delete event?' : 'Add seats'}
              event={action.event} busy={page.busy} onClose={() => setAction(null)}
              onConfirm={confirmAction} confirmLabel={action.type === 'delete' ? 'Delete permanently' : 'Add seats'}>
              {action.type === 'delete' ? <p>Deleting event {action.event.code} is permanent.</p> : (
                <label>Additional seats ({action.event.available_seats} currently available)
                  <input type="number" name="seats" min="1" max="2147483647" step="1" required />
                </label>
              )}
            </TicketDialog>
          )}
        </>
      )}
    </TicketPage>
  )
}

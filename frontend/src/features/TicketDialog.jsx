import { useEffect, useId, useRef } from 'react'
import { formatDate } from './ticketing.js'

export default function TicketDialog({ title, event, busy, onClose, onConfirm, confirmLabel, disabled, destructive, children }) {
  const dialog = useRef(null)
  const titleId = useId()
  useEffect(() => {
    const element = dialog.current
    element.showModal()
    return () => element.close()
  }, [])

  function submit(e) {
    e.preventDefault()
    if (!busy && !disabled) onConfirm(e)
  }

  return (
    <dialog ref={dialog} className="ticket-dialog" aria-labelledby={titleId}
      onCancel={e => { e.preventDefault(); if (!busy) onClose() }}>
      <form onSubmit={submit}>
        <div className="dialog-heading">
          <h2 id={titleId}>{title}</h2>
          <button type="button" aria-label="Close dialog" disabled={busy} onClick={onClose}>×</button>
        </div>
        <div className="dialog-event">
          <strong>{event.name}</strong>
          <p>{formatDate(event.starts_at)} · {event.venue}</p>
        </div>
        {children}
        <footer>
          <button type="button" disabled={busy} onClick={onClose}>Go back</button>
          <button type="submit" className={destructive ? 'danger' : 'primary'} disabled={busy || disabled}>{busy ? 'Please wait…' : confirmLabel}</button>
        </footer>
      </form>
    </dialog>
  )
}

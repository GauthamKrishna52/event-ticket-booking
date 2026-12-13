import './ticket-pages.css'

export default function TicketPage({ title, page, action, children }) {
  return (
    <section className="ticket-desk">
      <div className="desk-heading">
        <h1>{title}</h1>
        {action}
      </div>
      {page.notice && (
        <div className="desk-notice" role="status">
          <span>{page.notice}</span>
          <button onClick={page.dismiss} aria-label="Dismiss message">×</button>
        </div>
      )}
      {page.loadError ? <p role="alert">{page.loadError} <button onClick={page.reload}>Retry</button></p>
        : page.data === null ? <p role="status">Loading…</p> : children}
    </section>
  )
}

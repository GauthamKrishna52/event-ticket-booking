import './ticket-pages.css'

export default function TicketPage({ title, page, children }) {
  return (
    <section className="ticket-desk">
      <h1>{title}</h1>
      <div role="status">{page.notice && <p className="desk-notice">{page.notice}</p>}</div>
      {page.loadError ? <p role="alert">{page.loadError} <button onClick={page.reload}>Retry</button></p>
        : page.data === null ? <p role="status">Loading…</p> : children}
    </section>
  )
}

import { formatDate } from './ticketing.js'

export default function EventDetails({ event, children }) {
  const start = new Date(event.starts_at)
  return (
    <>
      <time className="date-tile" dateTime={event.starts_at}>
        <span>{start.toLocaleDateString(undefined, { weekday: 'short' })}</span>
        <strong>{start.getDate()}</strong>
        <span>{start.toLocaleDateString(undefined, { month: 'short' })}</span>
      </time>
      <div className="event-details">
        <div className="event-meta">
          <span>{event.category}</span>
          <small>{event.code}</small>
        </div>
        <h2>{event.name}</h2>
        <div className="event-info">
          <span><i className="clock" aria-hidden="true" />{formatDate(event.starts_at)}</span>
          <span><i className="pin" aria-hidden="true" />{event.venue}</span>
        </div>
        {children}
      </div>
    </>
  )
}

export const formatDate = (value) => new Date(value).toLocaleString(undefined, {
  dateStyle: 'medium', timeStyle: 'short',
})

export function matchesFilters(event, filters) {
  const text = [event.name, event.venue, event.category, event.code].join(' ').toLowerCase()
  const words = (filters.query || '').trim().toLowerCase().split(/\s+/)
  if (!words.every(word => text.includes(word))) return false
  if (filters.category && filters.category !== event.category) return false
  if (filters.min && Number(event.ticket_price) < Number(filters.min)) return false
  if (filters.max && Number(event.ticket_price) > Number(filters.max)) return false
  const starts = new Date(event.starts_at)
  if (filters.from && starts < new Date(filters.from + 'T00:00:00')) return false
  if (filters.to && starts > new Date(filters.to + 'T23:59:59.999')) return false
  return true
}

export function canBook(event, now) {
  return event.available_seats > 0 && Date.parse(event.starts_at) > now
}

export function canCancel(status, event, now) {
  return status === 'confirmed' && event && Date.parse(event.starts_at) > now
}

export function isTicketTorn(status, event, now) {
  return status === 'confirmed' && Date.parse(event?.starts_at) <= now
}

export function priceLabel(price, tickets = 1) {
  const [whole, fraction = ''] = String(price).split('.')
  const cents = (BigInt(whole) * 100n + BigInt(fraction.padEnd(2, '0'))) * BigInt(tickets)
  if (!cents) return 'Free'
  return (cents / 100n).toLocaleString('en-IN') + '.' + String(cents % 100n).padStart(2, '0')
}

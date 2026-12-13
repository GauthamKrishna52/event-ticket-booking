export function localStart(value) {
  const date = new Date(value)
  const local = new Date(date.getTime() - date.getTimezoneOffset() * 60_000)
  return local.toISOString().slice(0, 16)
}

export function eventPayload(fields, original) {
  const payload = {}
  for (const key of ['code', 'name', 'venue', 'category', 'ticket_price']) {
    const value = fields.get(key).trim()
    if (!original || value !== String(original[key])) payload[key] = value
  }
  const start = fields.get('starts_at')
  if (!original || start !== localStart(original.starts_at)) {
    payload.starts_at = new Date(start).toISOString()
  }
  if (!original) payload.available_seats = Number(fields.get('available_seats'))
  return payload
}

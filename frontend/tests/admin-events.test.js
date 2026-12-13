import test from 'node:test'
import assert from 'node:assert/strict'
import { eventPayload, localStart } from '../src/features/admin/eventFields.js'

const event = { code: 'ABC', name: 'Night show', venue: 'Hall', category: 'Music',
  starts_at: '2030-06-02T17:30:15.123Z', ticket_price: '25.00', available_seats: 4 }

function fields() {
  const data = new FormData()
  for (const [key, value] of Object.entries(event)) data.set(key, value)
  data.set('starts_at', localStart(event.starts_at))
  return data
}

test('editing a title sends only the changed field, preserving inventory and start precision', () => {
  const data = fields()
  data.set('name', ' Later show ')
  assert.deepEqual(eventPayload(data, event), { name: 'Later show' })
})

test('creation sends an integer seat count and a timezone-aware start', () => {
  const payload = eventPayload(fields())
  assert.equal(payload.available_seats, 4)
  assert.equal(payload.starts_at, new Date(localStart(event.starts_at)).toISOString())
  assert.equal(payload.ticket_price, '25.00')
})

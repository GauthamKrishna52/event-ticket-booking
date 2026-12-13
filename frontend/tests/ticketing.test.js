import test from 'node:test'
import assert from 'node:assert/strict'
import { matchesFilters, canBook, canCancel, isTicketTorn, priceLabel } from '../src/features/ticketing.js'

const event = { code: 'SJ-45', name: 'Summer Jazz', venue: 'Town Hall', category: 'Music', starts_at: '2030-08-01T18:00:00Z', ticket_price: '25.50', available_seats: 2 }
const start = Date.parse(event.starts_at)

test('filters combine name, venue, category and inclusive price bounds', () => {
  assert.ok(matchesFilters(event, { query: 'jazz hall', category: 'Music', min: '25.50', max: '25.50' }))
  assert.equal(matchesFilters(event, { max: '0' }), false)
})

test('booking requires available seats and a future start', () => {
  assert.ok(canBook(event, start - 1))
  assert.equal(canBook(event, start), false)
  assert.equal(canBook({ ...event, available_seats: 0 }, start - 1), false)
})

test('only confirmed future bookings can be cancelled', () => {
  assert.ok(canCancel('confirmed', event, start - 1))
  assert.equal(canCancel('confirmed', event, start), false)
  assert.equal(canCancel('cancelled', event, start - 1), false)
})

test('only confirmed tickets tear at the event start and stay torn afterwards', () => {
  assert.equal(isTicketTorn('confirmed', event, start - 1), false)
  assert.equal(isTicketTorn('confirmed', event, start), true)
  assert.equal(isTicketTorn('confirmed', event, start + 1), true)
  assert.equal(isTicketTorn('cancelled', event, start + 1), false)
  assert.equal(isTicketTorn('confirmed', undefined, start + 1), false)
})

test('one search matches across fields and combines with filters', () => {
  for (const query of ['JAZZ hall', ' music  sj-45 ', 'town']) {
    assert.ok(matchesFilters(event, { query }))
  }
  assert.equal(matchesFilters(event, { query: 'jazz arena' }), false)
  assert.equal(matchesFilters(event, { query: 'SJ-45', category: 'Film' }), false)
})

test('ticket totals preserve decimal prices and identify free admission', () => {
  assert.equal(priceLabel('0.10', 3), '0.30')
  assert.equal(priceLabel('100.50', 2), '201.00')
  assert.equal(priceLabel('0.00', 2), 'Free')
})

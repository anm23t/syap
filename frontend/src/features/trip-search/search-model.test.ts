import { describe, expect, it } from 'vitest'
import type { Trip } from '../../entities/trip/trip'
import { formatPrice, formatSeatCount, getTotalPrice } from '../../entities/trip/trip'
import {
  getNextCalendarDate,
  getVladivostokDate,
  getVladivostokTime,
} from '../../shared/lib/vladivostok-date'
import { demoLocations, districtFilter } from './demo-locations'
import {
  defaultFilters,
  filterTrips,
  swapLocations,
  toSearchCriteria,
  validateSearch,
} from './search-model'

const today = '2027-01-02'
const { station, campus, semyonovskaya } = demoLocations
const validDraft = { ...defaultFilters, from: station.id, to: campus.id, date: today }
const now = new Date('2027-01-01T14:00:00Z')

function trip(changes: Partial<Trip> = {}): Trip {
  return {
    id: 1,
    from: station,
    to: campus,
    departure: '2027-01-01T14:30:00Z',
    status: 'open',
    pricePerSeat: 120,
    freeSeats: 2,
    driver: { name: 'Анна', surnameInitial: 'М', rating: 4.9 },
    car: { make: 'Toyota', model: 'Aqua', color: 'белая' },
    ...changes,
  }
}

describe('валидация формы поиска', () => {
  it('принимает разные точки, местную текущую дату, положительное число мест и нулевую цену', () => {
    const draft = { ...validDraft, minPrice: '0', maxPrice: '0' }
    expect(validateSearch(draft, today)).toEqual({})
    expect(toSearchCriteria(draft)).toMatchObject({ seats: 1, minPrice: 0, maxPrice: 0 })
    expect(toSearchCriteria(validDraft)).toMatchObject({ minPrice: null, maxPrice: null })
  })

  it('проверяет обе точки и запрещает совпадение точек', () => {
    expect(validateSearch({ ...validDraft, from: 'toString', to: '' }, today)).toMatchObject({
      from: expect.any(String),
      to: expect.any(String),
    })
    expect(validateSearch({ ...validDraft, to: validDraft.from }, today)).toHaveProperty('to')
  })

  it('разрешает поиск между разными точками одного района', () => {
    const center = districtFilter(station.district)
    expect(validateSearch({ ...validDraft, from: center, to: center }, today)).toEqual({})
  })

  it.each(['', '2027-02-29', '2027-01-01'])('отклоняет недопустимую дату %j', (date) => {
    expect(validateSearch({ ...validDraft, date }, today)).toHaveProperty('date')
  })

  it.each(['', '0', '-1', '1.5', 'Infinity', '9007199254740992'])(
    'отклоняет недопустимое количество мест %j',
    (seats) => {
      expect(validateSearch({ ...validDraft, seats }, today)).toHaveProperty('seats')
    },
  )

  it.each([' ', '0x10', '1e3', '-1', '0.5', '9007199254740992'])(
    'отклоняет нецелую или недесятичную цену %j в обеих границах',
    (price) => {
      expect(
        validateSearch({ ...validDraft, minPrice: price, maxPrice: price }, today),
      ).toMatchObject({
        minPrice: expect.any(String),
        maxPrice: expect.any(String),
      })
    },
  )

  it('отклоняет перевёрнутые интервалы и часы за пределами суток', () => {
    expect(
      validateSearch(
        { ...validDraft, earliest: '23:00', latest: '03:00', minPrice: '200', maxPrice: '100' },
        today,
      ),
    ).toMatchObject({ latest: expect.any(String), maxPrice: expect.any(String) })
    expect(validateSearch({ ...validDraft, earliest: '24:00' }, today)).toHaveProperty('earliest')
  })

  it('меняет направление, сохраняя остальные поля', () => {
    const draft = { ...validDraft, minPrice: '200', earliest: '20:00', seats: '3' }
    const swapped = swapLocations(draft)
    expect(swapped).toEqual({ ...draft, from: draft.to, to: draft.from })
    expect(swapLocations(swapped)).toEqual(draft)
  })
})

describe('выдача', () => {
  it('учитывает смену суток и года во Владивостоке до полуночи UTC', () => {
    const before = new Date('2026-12-31T13:59:59Z')
    const after = new Date('2026-12-31T14:00:00Z')
    expect(getVladivostokDate(before)).toBe('2026-12-31')
    expect(getVladivostokDate(after)).toBe('2027-01-01')
    expect(getVladivostokTime(after)).toBe('00:00')
    expect(getNextCalendarDate('2026-12-31')).toBe('2027-01-01')
  })

  it('исключает прошлые, текущие, закрытые, заполненные и относящиеся к другому местному дню поездки', () => {
    const trips = [
      trip({ id: 1 }),
      trip({ id: 2, departure: '2027-01-01T13:59:59Z' }),
      trip({ id: 3, departure: now.toISOString() }),
      trip({ id: 4, status: 'cancelled' }),
      trip({ id: 5, status: 'completed' }),
      trip({ id: 6, freeSeats: 1 }),
      trip({ id: 7, departure: '2027-01-02T14:00:00Z' }),
    ]
    const criteria = toSearchCriteria({ ...validDraft, seats: '2' })
    expect(filterTrips(trips, criteria, now).map(({ id }) => id)).toEqual([1])
  })

  it('различает район, точку и направление', () => {
    const trips = [
      trip(),
      trip({ id: 2, from: semyonovskaya }),
      trip({ id: 3, from: campus, to: station }),
    ]
    expect(filterTrips(trips, toSearchCriteria(validDraft), now).map(({ id }) => id)).toEqual([1])
    expect(
      filterTrips(
        trips,
        toSearchCriteria({ ...validDraft, from: districtFilter(station.district) }),
        now,
      ).map(({ id }) => id),
    ).toEqual([1, 2])
    expect(
      filterTrips(trips, toSearchCriteria(swapLocations(validDraft)), now).map(({ id }) => id),
    ).toEqual([3])
  })

  it('включает обе границы интервала и цены за место, независимо от запрошенного итога', () => {
    const trips = [
      trip(),
      trip({ id: 2, departure: '2027-01-01T15:00:00Z', pricePerSeat: 180 }),
      trip({ id: 3, departure: '2027-01-01T14:29:00Z' }),
      trip({ id: 4, departure: '2027-01-01T15:01:00Z' }),
      trip({ id: 5, pricePerSeat: 119 }),
      trip({ id: 6, pricePerSeat: 181 }),
    ]
    const criteria = toSearchCriteria({
      ...validDraft,
      earliest: '00:30',
      latest: '01:00',
      minPrice: '120',
      maxPrice: '180',
      seats: '2',
    })
    expect(filterTrips(trips, criteria, now).map(({ id }) => id)).toEqual([1, 2])
  })

  it('фильтрует бесплатные поездки при верхней границе 0', () => {
    const criteria = toSearchCriteria({ ...validDraft, maxPrice: '0' })
    expect(
      filterTrips([trip(), trip({ id: 2, pricePerSeat: 0 })], criteria, now).map(({ id }) => id),
    ).toEqual([2])
  })

  it('сначала сортирует по моменту выезда, затем по числовому ID', () => {
    const trips = [
      trip({ id: 10 }),
      trip({ id: 1, departure: '2027-01-01T14:45:00Z' }),
      trip({ id: 2, departure: '2027-01-02T00:30:00+10:00' }),
    ]
    expect(filterTrips(trips, toSearchCriteria(validDraft), now).map(({ id }) => id)).toEqual([
      2, 10, 1,
    ])
  })

  it('показывает итог за запрошенные места в рублях', () => {
    expect(getTotalPrice(240, 3)).toBe(720)
    expect(formatPrice(720)).toMatch(/^720\s₽$/)
    expect(formatPrice(0)).toMatch(/^0\s₽$/)
    expect([1, 2, 5, 11, 21].map(formatSeatCount)).toEqual([
      '1 место',
      '2 места',
      '5 мест',
      '11 мест',
      '21 место',
    ])
  })
})

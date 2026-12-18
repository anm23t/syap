import type { Trip } from '../../entities/trip/trip'
import { getNextCalendarDate, getVladivostokDate } from '../../shared/lib/vladivostok-date'
import { demoLocations } from './demo-locations'
import { defaultFilters, filterTrips, toSearchCriteria } from './search-model'
import type { SearchCriteria, SearchDraft } from './search-model'

const demoDelay = 400
const { station, campus, semyonovskaya } = demoLocations

const demoDrivers = {
  anna: {
    driver: { name: 'Анна', surnameInitial: 'М', rating: 4.9 },
    car: { make: 'Toyota', model: 'Aqua', color: 'белая' },
  },
  ilya: {
    driver: { name: 'Илья', surnameInitial: 'К', rating: 5 },
    car: { make: 'Honda', model: 'Fit', color: 'синяя' },
  },
  maria: {
    driver: { name: 'Мария', surnameInitial: 'С', rating: null },
    car: { make: 'Nissan', model: 'Note', color: 'серебристая' },
  },
} satisfies Record<string, Pick<Trip, 'driver' | 'car'>>

interface DemoDeparture {
  id: number
  time: string
  driver: keyof typeof demoDrivers
  price: number
  seats: number
  tomorrow?: boolean
  from?: Trip['from']
  to?: Trip['to']
  status?: Trip['status']
}

const demoDepartures: readonly DemoDeparture[] = [
  { id: 101, time: '07:50', driver: 'maria', price: 180, seats: 2 },
  { id: 102, time: '11:20', driver: 'anna', price: 200, seats: 3 },
  { id: 103, time: '15:40', driver: 'ilya', price: 240, seats: 1 },
  { id: 104, time: '18:30', driver: 'maria', price: 150, seats: 2 },
  { id: 105, time: '21:50', driver: 'anna', price: 220, seats: 3 },
  { id: 106, time: '23:30', driver: 'ilya', price: 260, seats: 2 },
  { id: 201, time: '08:15', driver: 'anna', price: 200, seats: 3, tomorrow: true },
  { id: 202, time: '10:40', driver: 'ilya', price: 240, seats: 2, tomorrow: true },
  { id: 203, time: '18:20', driver: 'maria', price: 0, seats: 1, tomorrow: true },
  { id: 301, time: '13:10', driver: 'ilya', price: 220, seats: 2, from: campus, to: station },
  { id: 302, time: '23:40', driver: 'maria', price: 170, seats: 2, from: campus, to: station },
  {
    id: 303,
    time: '16:10',
    driver: 'anna',
    price: 210,
    seats: 3,
    from: campus,
    to: station,
    tomorrow: true,
  },
  { id: 401, time: '20:15', driver: 'ilya', price: 180, seats: 2, from: semyonovskaya },
  {
    id: 402,
    time: '12:00',
    driver: 'maria',
    price: 120,
    seats: 2,
    from: semyonovskaya,
    tomorrow: true,
  },
  {
    id: 403,
    time: '12:10',
    driver: 'anna',
    price: 80,
    seats: 2,
    to: semyonovskaya,
    tomorrow: true,
  },
  {
    id: 501,
    time: '13:00',
    driver: 'anna',
    price: 100,
    seats: 3,
    tomorrow: true,
    status: 'cancelled',
  },
  { id: 502, time: '15:00', driver: 'maria', price: 100, seats: 0, tomorrow: true },
]

export function createDemoTrips(now: Date): Trip[] {
  const today = getVladivostokDate(now)
  const tomorrow = getNextCalendarDate(today)

  return demoDepartures.map((entry) => ({
    id: entry.id,
    from: entry.from ?? station,
    to: entry.to ?? campus,
    // Расписание демо задано по местным часам Владивостока (UTC+10).
    departure: new Date(
      `${entry.tomorrow ? tomorrow : today}T${entry.time}:00+10:00`,
    ).toISOString(),
    status: entry.status ?? 'open',
    pricePerSeat: entry.price,
    freeSeats: entry.seats,
    ...demoDrivers[entry.driver],
  }))
}

export function getDefaultDraft(trips: readonly Trip[], now: Date): SearchDraft {
  const date = getVladivostokDate(now)
  const todayDraft = { ...defaultFilters, from: station.id, to: campus.id, date }
  const afterLoad = new Date(now.getTime() + demoDelay)
  if (filterTrips(trips, toSearchCriteria(todayDraft), afterLoad).length) {
    return todayDraft
  }

  return { ...todayDraft, date: getNextCalendarDate(date) }
}

export function createDemoSearch(trips: readonly Trip[], failOnce: boolean) {
  let shouldFail = failOnce

  return function search(criteria: SearchCriteria, signal: AbortSignal): Promise<Trip[]> {
    return new Promise((resolve, reject) => {
      if (signal.aborted) {
        reject(signal.reason)
        return
      }

      function cancel() {
        clearTimeout(timer)
        reject(signal.reason)
      }

      const timer = setTimeout(() => {
        signal.removeEventListener('abort', cancel)
        if (shouldFail) {
          shouldFail = false
          reject(new Error('Демонстрационная ошибка поиска'))
          return
        }

        resolve(filterTrips(trips, criteria, new Date()))
      }, demoDelay)

      signal.addEventListener('abort', cancel, { once: true })
    })
  }
}

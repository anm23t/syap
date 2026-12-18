import type { MeetingPoint, Trip } from '../../entities/trip/trip'
import { getVladivostokDate, getVladivostokTime } from '../../shared/lib/vladivostok-date'
import { demoDistricts, demoPoints, districtFilter } from './demo-locations'

export interface SearchDraft {
  from: string
  to: string
  date: string
  seats: string
  earliest: string
  latest: string
  minPrice: string
  maxPrice: string
}

export interface SearchCriteria {
  from: string
  to: string
  date: string
  seats: number
  earliest: string
  latest: string
  minPrice: number | null
  maxPrice: number | null
}

type SearchErrors = Partial<Record<keyof SearchDraft, string>>

export const extraFields = ['earliest', 'latest', 'minPrice', 'maxPrice'] as const
export const searchFieldOrder = ['from', 'to', 'date', 'seats', ...extraFields] as const
export const defaultFilters = { seats: '1', earliest: '', latest: '', minPrice: '', maxPrice: '' }

const validSelections = new Set([
  ...demoPoints.map((point) => point.id),
  ...demoDistricts.map(districtFilter),
])

export function swapLocations(draft: SearchDraft): SearchDraft {
  return { ...draft, from: draft.to, to: draft.from }
}

export function validateSearch(draft: SearchDraft, today: string): SearchErrors {
  const errors: SearchErrors = {}

  if (!validSelections.has(draft.from)) {
    errors.from = 'Выберите точку или район отправления.'
  }

  if (!validSelections.has(draft.to)) {
    errors.to = 'Выберите точку или район назначения.'
  } else if (draft.from === draft.to && !draft.to.startsWith('district:')) {
    errors.to = 'Выберите другую точку назначения.'
  }

  const parsedDate = new Date(draft.date)
  if (
    !/^\d{4}-\d{2}-\d{2}$/.test(draft.date) ||
    Number.isNaN(parsedDate.getTime()) ||
    !parsedDate.toISOString().startsWith(draft.date)
  ) {
    errors.date = 'Укажите дату поездки.'
  } else if (draft.date < today) {
    errors.date = 'Выберите сегодня или более позднюю дату по Владивостоку.'
  }

  const seats = Number(draft.seats)
  if (!/^\d+$/.test(draft.seats) || !Number.isSafeInteger(seats) || seats < 1) {
    errors.seats = 'Укажите целое число от 1.'
  }

  for (const field of ['earliest', 'latest'] as const) {
    if (draft[field] && !/^([01]\d|2[0-3]):[0-5]\d$/.test(draft[field])) {
      errors[field] = 'Укажите время в пределах выбранного дня.'
    }
  }

  if (
    !errors.earliest &&
    !errors.latest &&
    draft.earliest &&
    draft.latest &&
    draft.latest < draft.earliest
  ) {
    errors.latest = 'Конец интервала должен быть не раньше начала.'
  }

  for (const field of ['minPrice', 'maxPrice'] as const) {
    const price = Number(draft[field])
    if (draft[field] && (!/^\d+$/.test(draft[field]) || !Number.isSafeInteger(price))) {
      errors[field] = 'Укажите целое число рублей от 0.'
    }
  }

  if (
    !errors.minPrice &&
    !errors.maxPrice &&
    draft.minPrice &&
    draft.maxPrice &&
    Number(draft.maxPrice) < Number(draft.minPrice)
  ) {
    errors.maxPrice = 'Цена «до» должна быть не ниже цены «от».'
  }

  return errors
}

export function toSearchCriteria(draft: SearchDraft): SearchCriteria {
  return {
    ...draft,
    seats: Number(draft.seats),
    minPrice: draft.minPrice === '' ? null : Number(draft.minPrice),
    maxPrice: draft.maxPrice === '' ? null : Number(draft.maxPrice),
  }
}

function matchesSelection(point: MeetingPoint, selection: string) {
  return point.id === selection || districtFilter(point.district) === selection
}

export function filterTrips(trips: readonly Trip[], criteria: SearchCriteria, now: Date) {
  const matches = []

  for (const trip of trips) {
    const departure = new Date(trip.departure)
    if (
      trip.status !== 'open' ||
      departure <= now ||
      trip.freeSeats < criteria.seats ||
      !matchesSelection(trip.from, criteria.from) ||
      !matchesSelection(trip.to, criteria.to) ||
      getVladivostokDate(departure) !== criteria.date ||
      (criteria.minPrice !== null && trip.pricePerSeat < criteria.minPrice) ||
      (criteria.maxPrice !== null && trip.pricePerSeat > criteria.maxPrice)
    ) {
      continue
    }

    const time = getVladivostokTime(departure)
    if (
      (criteria.earliest && time < criteria.earliest) ||
      (criteria.latest && time > criteria.latest)
    ) {
      continue
    }

    matches.push({ trip, timestamp: departure.getTime() })
  }

  return matches
    .sort((left, right) => left.timestamp - right.timestamp || left.trip.id - right.trip.id)
    .map(({ trip }) => trip)
}

export function selectionName(selection: string) {
  return demoPoints.find(({ id }) => id === selection)?.name ?? selection.slice('district:'.length)
}

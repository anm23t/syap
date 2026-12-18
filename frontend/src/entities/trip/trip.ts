export interface MeetingPoint {
  id: string
  name: string
  district: string
  address: string
  coordinates?: { latitude: number; longitude: number }
}

export interface Trip {
  id: number
  from: MeetingPoint
  to: MeetingPoint
  departure: string
  status: 'open' | 'cancelled' | 'completed'
  pricePerSeat: number
  freeSeats: number
  driver: { name: string; surnameInitial: string; rating: number | null }
  car: { make: string; model: string; color: string }
}

const rubles = new Intl.NumberFormat('ru-RU', {
  style: 'currency',
  currency: 'RUB',
  maximumFractionDigits: 0,
})

const counts = new Intl.PluralRules('ru-RU')

export function formatPrice(price: number) {
  return rubles.format(price)
}

export function getTotalPrice(pricePerSeat: number, seats: number) {
  return pricePerSeat * seats
}

export function formatSeatCount(seats: number) {
  const count = counts.select(seats)
  return `${seats} ${count === 'one' ? 'место' : count === 'few' ? 'места' : 'мест'}`
}

export function formatTripCount(trips: number) {
  const count = counts.select(trips)
  return `${trips} ${count === 'one' ? 'поездка' : count === 'few' ? 'поездки' : 'поездок'}`
}

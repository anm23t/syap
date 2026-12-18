import { ChevronDown, Circle, MapPin, Star } from 'lucide-react'
import { getVladivostokTime } from '../../shared/lib/vladivostok-date'
import { formatPrice, formatSeatCount, getTotalPrice } from './trip'
import type { Trip } from './trip'

const ratingFormat = new Intl.NumberFormat('ru-RU', {
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
})

export function TripCard({ trip, seats }: { trip: Trip; seats: number }) {
  const { from, to, departure, pricePerSeat, freeSeats, driver, car } = trip
  const headingId = `trip-heading-${trip.id}`

  return (
    <article className="trip-card" aria-labelledby={headingId}>
      <div className="trip-card-body">
        <div className="trip-overview">
          <div className="trip-route">
            <time className="trip-time" dateTime={departure}>
              {getVladivostokTime(new Date(departure))}
            </time>
            <h3 id={headingId} className="trip-stops">
              <span>
                <Circle size={12} strokeWidth={2.6} aria-hidden="true" />
                <span className="sr-only">Откуда: </span>
                {from.name}
              </span>
              <span>
                <MapPin size={16} aria-hidden="true" />
                <span className="sr-only">Куда: </span>
                {to.name}
              </span>
            </h3>
          </div>
          <div className="trip-price">
            <p>
              <strong>{formatPrice(pricePerSeat)}</strong>{' '}
              <span>{seats === 1 ? 'за 1 место' : 'за место'}</span>
            </p>
            {seats > 1 && (
              <p>
                <strong>{formatPrice(getTotalPrice(pricePerSeat, seats))}</strong>{' '}
                <span>за {formatSeatCount(seats)}</span>
              </p>
            )}
          </div>
        </div>
        <p className="trip-availability">Свободно {formatSeatCount(freeSeats)}</p>
      </div>
      <div className="trip-driver">
        <div>
          <p className="font-semibold">
            {driver.name} {driver.surnameInitial}.
          </p>
          <p className="text-sm text-muted">
            {car.make} {car.model}, {car.color}
          </p>
        </div>
        <p className="trip-rating">
          {driver.rating === null ? (
            'Нет отзывов'
          ) : (
            <>
              <Star size={15} aria-hidden="true" />
              <span className="sr-only">Рейтинг </span>
              {ratingFormat.format(driver.rating)}
            </>
          )}
        </p>
      </div>
      <details className="trip-details">
        <summary>
          Адреса и условия <ChevronDown size={18} aria-hidden="true" />
        </summary>
        <div className="trip-details-body">
          <dl>
            {[
              { label: 'Отправление', point: from },
              { label: 'Назначение', point: to },
            ].map(({ label, point }) => (
              <div key={label}>
                <dt>{label}</dt>
                <dd>
                  {point.name} · {point.address}
                </dd>
                {point.coordinates && (
                  <dd>
                    <a
                      href={`https://www.openstreetmap.org/?mlat=${point.coordinates.latitude}&mlon=${point.coordinates.longitude}`}
                    >
                      На карте
                    </a>
                  </dd>
                )}
              </div>
            ))}
          </dl>
          <p>
            Водитель подтверждает заявку целиком. Пока он не ответил, места не закреплены. Об оплате
            договариваются вне приложения.
          </p>
        </div>
      </details>
    </article>
  )
}

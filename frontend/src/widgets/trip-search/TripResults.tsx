import { RotateCcw, SearchX } from 'lucide-react'
import type { RefObject } from 'react'
import { TripCard } from '../../entities/trip/TripCard'
import { formatSeatCount, formatTripCount } from '../../entities/trip/trip'
import type { Trip } from '../../entities/trip/trip'
import { selectionName } from '../../features/trip-search/search-model'
import type { SearchCriteria } from '../../features/trip-search/search-model'
import { formatSearchDate } from '../../shared/lib/vladivostok-date'

interface TripResultsProps {
  headingRef: RefObject<HTMLHeadingElement | null>
  criteria: SearchCriteria
  result: { status: 'loading' } | { status: 'error' } | { status: 'success'; trips: Trip[] }
  onRetry: () => void
  onRestore: () => void
}

export function TripResults({
  headingRef,
  criteria,
  result,
  onRetry,
  onRestore,
}: TripResultsProps) {
  const count = result.status === 'success' ? result.trips.length : 0
  const status =
    result.status === 'loading'
      ? 'Ищем поездки…'
      : result.status === 'error'
        ? 'Поиск прервался'
        : count === 0
          ? 'Поездки не найдены'
          : formatTripCount(count)

  function refocus(action: () => void) {
    headingRef.current?.focus({ preventScroll: true })
    action()
  }

  return (
    <section className="trip-results" aria-labelledby="trips-heading">
      <div className="results-heading">
        <div>
          <h2 id="trips-heading" ref={headingRef} tabIndex={-1}>
            Поездки
          </h2>
          <p>
            {selectionName(criteria.from)} → {selectionName(criteria.to)}
            {' · '}
            <time dateTime={criteria.date}>{formatSearchDate(criteria.date)}</time>
            {' · '}
            {formatSeatCount(criteria.seats)}
          </p>
        </div>
        <p className="results-status" role="status">
          {status}
        </p>
      </div>
      <div aria-busy={result.status === 'loading'}>
        {result.status === 'loading' && (
          <div className="trip-grid" aria-hidden="true">
            {[0, 1].map((id) => (
              <div className="trip-card trip-skeleton" key={id}>
                <span />
                <span />
                <span />
                <span />
              </div>
            ))}
          </div>
        )}
        {result.status === 'error' && (
          <div className="trip-state">
            <RotateCcw size={22} aria-hidden="true" />
            <h3>Не удалось загрузить поездки</h3>
            <p>Повторите поиск с теми же параметрами.</p>
            <button type="button" className="button-primary" onClick={() => refocus(onRetry)}>
              Повторить поиск
            </button>
          </div>
        )}
        {result.status === 'success' && count === 0 && (
          <div className="trip-state">
            <SearchX size={22} aria-hidden="true" />
            <h3>По этим параметрам поездок нет</h3>
            <p>Попробуйте другую дату, меньше мест или вернитесь к демонстрационному маршруту.</p>
            <button type="button" className="button-primary" onClick={() => refocus(onRestore)}>
              Вернуться к примеру
            </button>
          </div>
        )}
        {result.status === 'success' && count > 0 && (
          <ul className="trip-grid">
            {result.trips.map((trip) => (
              <li key={trip.id}>
                <TripCard trip={trip} seats={criteria.seats} />
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  )
}

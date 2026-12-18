import { ArrowLeftRight, ChevronDown, Circle, Info, MapPin, Search } from 'lucide-react'
import { useState } from 'react'
import type { FormEvent } from 'react'
import { formatSearchDate, getVladivostokDate } from '../../shared/lib/vladivostok-date'
import { demoLocations } from './demo-locations'
import { swapLocations, validateSearch } from './search-model'
import type { SearchDraft } from './search-model'

const searchFieldOrder = ['from', 'to', 'date', 'seats'] as const
const locationFields = [
  { field: 'from', label: 'Откуда', Icon: Circle },
  { field: 'to', label: 'Куда', Icon: MapPin },
] as const

export function TripSearchForm() {
  const today = getVladivostokDate()
  const [draft, setDraft] = useState<SearchDraft>({
    from: 'demo-station',
    to: 'demo-campus',
    date: today,
    seats: '1',
  })
  const [submitted, setSubmitted] = useState<SearchDraft | null>(null)
  const [showErrors, setShowErrors] = useState(false)
  const errors = showErrors ? validateSearch(draft, today) : {}

  function changeField(field: keyof SearchDraft, value: string) {
    setDraft((current) => ({ ...current, [field]: value }))
    setSubmitted(null)
  }

  function handleSwap() {
    setDraft(swapLocations)
    setSubmitted(null)
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    const formErrors = validateSearch(draft, getVladivostokDate())
    const firstInvalid = searchFieldOrder.find((field) => formErrors[field])
    if (firstInvalid) {
      setShowErrors(true)
      setSubmitted(null)
      const control = event.currentTarget.elements.namedItem(firstInvalid)
      if (control instanceof HTMLElement) {
        requestAnimationFrame(() => control.focus())
      }
      return
    }

    setShowErrors(false)
    setSubmitted(draft)
  }

  return (
    <div className="search-module">
      <form className="search-form" aria-label="Поиск поездок" onSubmit={handleSubmit} noValidate>
        <div className="search-fields">
          <div className="route-fields">
            {locationFields.map(({ field, label, Icon }) => (
              <div className={'field route-field route-field-' + field} key={field}>
                <label htmlFor={'search-' + field}>{label}</label>
                <div className="select-shell">
                  <Icon className="location-icon" size={18} aria-hidden="true" />
                  <select
                    className="control route-control"
                    id={'search-' + field}
                    name={field}
                    required
                    value={draft[field]}
                    aria-invalid={Boolean(errors[field])}
                    aria-describedby={errors[field] ? 'error-' + field : undefined}
                    onChange={(event) => changeField(field, event.target.value)}
                  >
                    <option value="" disabled>
                      Выберите точку
                    </option>
                    {Object.entries(demoLocations).map(([id, name]) => (
                      <option key={id} value={id}>
                        {name}
                      </option>
                    ))}
                  </select>
                  <ChevronDown className="select-chevron" size={16} aria-hidden="true" />
                </div>
                {errors[field] && (
                  <p className="field-error" id={'error-' + field}>
                    {errors[field]}
                  </p>
                )}
              </div>
            ))}
            <button
              type="button"
              className="swap-button"
              aria-label="Поменять точки местами"
              onClick={handleSwap}
            >
              <ArrowLeftRight size={19} aria-hidden="true" />
            </button>
          </div>
          <div className="field date-field">
            <label htmlFor="search-date">Дата поездки</label>
            <input
              className="control date-control"
              id="search-date"
              name="date"
              type="date"
              required
              min={today}
              value={draft.date}
              aria-invalid={Boolean(errors.date)}
              aria-describedby={errors.date ? 'error-date search-timezone' : 'search-timezone'}
              onChange={(event) => changeField('date', event.target.value)}
            />
            <span className="sr-only" id="search-timezone">
              По времени Владивостока
            </span>
            {errors.date && (
              <p className="field-error" id="error-date">
                {errors.date}
              </p>
            )}
          </div>
          <div className="field seats-field">
            <label htmlFor="search-seats">Места</label>
            <input
              className="control"
              id="search-seats"
              name="seats"
              type="number"
              required
              min={1}
              step={1}
              value={draft.seats}
              aria-invalid={Boolean(errors.seats)}
              aria-describedby={errors.seats ? 'error-seats' : undefined}
              onChange={(event) => changeField('seats', event.target.value)}
            />
            {errors.seats && (
              <p className="field-error" id="error-seats">
                {errors.seats}
              </p>
            )}
          </div>
          <button type="submit" className="button-primary search-submit">
            <Search size={20} aria-hidden="true" />
            Найти
          </button>
        </div>
        <p className="demo-note">
          <Info size={17} aria-hidden="true" />
          <span>
            <strong>Деморежим.</strong> Доступны две точки для примера. Поиск поездок пока не
            подключён.
          </span>
        </p>
      </form>
      <div aria-live="polite">
        {submitted && (
          <section className="search-summary" aria-labelledby="summary-heading">
            <h2 id="summary-heading">Параметры поиска</h2>
            <dl>
              <div>
                <dt>Маршрут</dt>
                <dd>
                  {demoLocations[submitted.from]} <span aria-label="до">→</span>{' '}
                  {demoLocations[submitted.to]}
                </dd>
              </div>
              <div>
                <dt>Дата по Владивостоку</dt>
                <dd>
                  <time dateTime={submitted.date}>{formatSearchDate(submitted.date)}</time>
                </dd>
              </div>
              <div>
                <dt>Места</dt>
                <dd>{Number(submitted.seats)}</dd>
              </div>
            </dl>
            <p>Параметры проверены. Поиск поездок ещё не подключён.</p>
          </section>
        )}
      </div>
    </div>
  )
}

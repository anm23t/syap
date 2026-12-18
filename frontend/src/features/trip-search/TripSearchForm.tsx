import { ChevronDown, Search, SlidersHorizontal } from 'lucide-react'
import { useState } from 'react'
import type { FormEvent } from 'react'
import { getVladivostokDate } from '../../shared/lib/vladivostok-date'
import { RouteFields } from './RouteFields'
import { SearchInput } from './SearchInput'
import {
  defaultFilters,
  extraFields,
  searchFieldOrder,
  swapLocations,
  validateSearch,
} from './search-model'
import type { SearchDraft } from './search-model'

const extraInputs = [
  { name: 'earliest', label: 'Выезд с', type: 'time' },
  { name: 'latest', label: 'Выезд до', type: 'time' },
  { name: 'minPrice', label: 'Цена за место от, ₽', type: 'text', inputMode: 'numeric' },
  { name: 'maxPrice', label: 'Цена за место до, ₽', type: 'text', inputMode: 'numeric' },
] as const

interface TripSearchFormProps {
  draft: SearchDraft
  hasAppliedFilters: boolean
  onChange: (draft: SearchDraft) => void
  onApply: (draft: SearchDraft, action: 'submit' | 'reset') => void
}

export function TripSearchForm({
  draft,
  hasAppliedFilters,
  onChange,
  onApply,
}: TripSearchFormProps) {
  const [expanded, setExpanded] = useState(false)
  const [showErrors, setShowErrors] = useState(false)
  const today = getVladivostokDate()
  const errors = showErrors ? validateSearch(draft, today) : {}
  const extraCount = extraFields.filter((field) => Boolean(draft[field])).length
  const canReset = hasAppliedFilters || draft.seats !== defaultFilters.seats || extraCount > 0

  function changeField(field: keyof SearchDraft, value: string) {
    onChange({ ...draft, [field]: value })
  }

  function applyDraft(
    nextDraft: SearchDraft,
    form: HTMLFormElement | null,
    action: 'submit' | 'reset',
  ) {
    const formErrors = validateSearch(nextDraft, getVladivostokDate())
    const firstInvalid = searchFieldOrder.find((field) => formErrors[field])
    if (firstInvalid) {
      setShowErrors(true)
      if (extraFields.some((field) => formErrors[field])) {
        setExpanded(true)
      }
      requestAnimationFrame(() => {
        const control = form?.elements.namedItem(firstInvalid)
        if (control instanceof HTMLElement) {
          control.focus()
        }
      })
      return
    }

    setShowErrors(false)
    onApply(nextDraft, action)
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    applyDraft(draft, event.currentTarget, 'submit')
  }

  return (
    <form className="search-form" aria-label="Поиск поездок" onSubmit={handleSubmit} noValidate>
      <div className="search-fields">
        <RouteFields
          values={draft}
          errors={errors}
          onChange={changeField}
          onSwap={() => onChange(swapLocations(draft))}
        />
        <SearchInput
          label="Дата поездки"
          name="date"
          className="date-control"
          type="date"
          required
          min={today}
          value={draft.date}
          hint="По времени Владивостока"
          error={errors.date}
          onChange={(event) => changeField('date', event.target.value)}
        />
        <SearchInput
          label="Места"
          name="seats"
          type="number"
          required
          min={1}
          step={1}
          value={draft.seats}
          error={errors.seats}
          onChange={(event) => changeField('seats', event.target.value)}
        />
        <button type="submit" className="button-primary search-submit">
          <Search size={20} aria-hidden="true" />
          Найти
        </button>
      </div>
      <div className="filter-toolbar">
        <button
          type="button"
          className="button-text filter-toggle"
          aria-expanded={expanded}
          aria-controls="extra-search-filters"
          onClick={() => setExpanded(!expanded)}
        >
          <SlidersHorizontal size={17} aria-hidden="true" />
          Фильтры{extraCount > 0 && ` (${extraCount})`}
          <ChevronDown size={16} aria-hidden="true" />
        </button>
        <button
          type="button"
          className="button-text"
          disabled={!canReset}
          onClick={(event) => {
            const reset = { ...draft, ...defaultFilters }
            onChange(reset)
            applyDraft(reset, event.currentTarget.form, 'reset')
          }}
        >
          Сбросить фильтры
        </button>
      </div>
      <div id="extra-search-filters">
        {expanded && (
          <fieldset className="extra-search-fields">
            <legend className="sr-only">Время выезда и цена за место</legend>
            {extraInputs.map(({ name, label, ...input }) => (
              <SearchInput
                {...input}
                key={name}
                name={name}
                label={label}
                value={draft[name]}
                error={errors[name]}
                onChange={(event) => changeField(name, event.target.value)}
              />
            ))}
            <button type="submit" className="button-text apply-filters">
              Применить фильтры
            </button>
          </fieldset>
        )}
      </div>
    </form>
  )
}

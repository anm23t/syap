import { useRef, useState } from 'react'
import { TripSearchForm } from '../../features/trip-search/TripSearchForm'
import { toSearchCriteria } from '../../features/trip-search/search-model'
import type { SearchDraft } from '../../features/trip-search/search-model'
import { useTripSearch } from '../../features/trip-search/useTripSearch'
import { TripResults } from './TripResults'

export function TripSearch({ failOnce }: { failOnce: boolean }) {
  const { initialDraft, defaultDraft, criteria, result, search } = useTripSearch(failOnce)
  const [draft, setDraft] = useState(initialDraft)
  const resultsHeading = useRef<HTMLHeadingElement>(null)
  const hasAppliedFilters =
    criteria.seats !== 1 ||
    Boolean(criteria.earliest || criteria.latest) ||
    criteria.minPrice !== null ||
    criteria.maxPrice !== null

  function apply(nextDraft: SearchDraft, action: 'submit' | 'reset') {
    search(toSearchCriteria(nextDraft))
    if (action === 'submit' && window.matchMedia('(width < 48rem)').matches) {
      resultsHeading.current?.focus({ preventScroll: true })
      resultsHeading.current?.scrollIntoView({ block: 'start' })
    }
  }

  function restore() {
    const nextDraft = defaultDraft()
    setDraft(nextDraft)
    search(toSearchCriteria(nextDraft))
  }

  return (
    <>
      <TripSearchForm
        draft={draft}
        onChange={setDraft}
        hasAppliedFilters={hasAppliedFilters}
        onApply={apply}
      />
      <TripResults
        headingRef={resultsHeading}
        criteria={criteria}
        result={result}
        onRetry={() => search(criteria)}
        onRestore={restore}
      />
    </>
  )
}

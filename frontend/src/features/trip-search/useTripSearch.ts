import { useEffect, useState } from 'react'
import type { Trip } from '../../entities/trip/trip'
import { createDemoSearch, createDemoTrips, getDefaultDraft } from './demo-search'
import { toSearchCriteria } from './search-model'
import type { SearchCriteria } from './search-model'

type SearchResult = { status: 'success'; trips: Trip[] } | { status: 'error' }

export function useTripSearch(failOnce: boolean) {
  const [demo] = useState(() => {
    const now = new Date()
    const trips = createDemoTrips(now)
    return {
      initialDraft: getDefaultDraft(trips, now),
      defaultDraft: () => getDefaultDraft(trips, new Date()),
      search: createDemoSearch(trips, failOnce),
    }
  })
  const [request, setRequest] = useState({ id: 0, criteria: toSearchCriteria(demo.initialDraft) })
  const [settled, setSettled] = useState<{ id: number; result: SearchResult } | null>(null)

  useEffect(() => {
    const controller = new AbortController()

    demo.search(request.criteria, controller.signal).then(
      (trips) => {
        if (!controller.signal.aborted) {
          setSettled({ id: request.id, result: { status: 'success', trips } })
        }
      },
      () => {
        if (!controller.signal.aborted) {
          setSettled({ id: request.id, result: { status: 'error' } })
        }
      },
    )

    return () => controller.abort()
  }, [demo, request])

  function search(criteria: SearchCriteria) {
    setRequest((current) => ({ id: current.id + 1, criteria }))
  }

  return {
    initialDraft: demo.initialDraft,
    defaultDraft: demo.defaultDraft,
    criteria: request.criteria,
    result: settled?.id === request.id ? settled.result : { status: 'loading' as const },
    search,
  }
}

import { afterEach, describe, expect, it, vi } from 'vitest'
import { createDemoSearch, createDemoTrips, getDefaultDraft } from './demo-search'
import { filterTrips, toSearchCriteria } from './search-model'

const duringDay = new Date('2026-12-31T00:00:00Z')

afterEach(() => {
  vi.useRealTimers()
})

describe('поиск в деморежиме', () => {
  it('выбирает сегодня днём и до последнего отправления', () => {
    const beforeLast = new Date('2026-12-31T13:29:00Z')
    for (const now of [duringDay, beforeLast]) {
      const trips = createDemoTrips(now)
      const draft = getDefaultDraft(trips, now)
      expect(draft.date).toBe('2026-12-31')
      expect(filterTrips(trips, toSearchCriteria(draft), now).length).toBeGreaterThan(0)
    }
  })

  it('после последнего отправления показывает завтра с переходом года', () => {
    const lateEvening = new Date('2026-12-31T13:55:00Z')
    const trips = createDemoTrips(lateEvening)
    const draft = getDefaultDraft(trips, lateEvening)
    expect(draft.date).toBe('2027-01-01')
    expect(filterTrips(trips, toSearchCriteria(draft), lateEvening).map(({ id }) => id)).toEqual([
      201, 202, 203,
    ])
  })

  it('возвращает только одну ошибку, а повтор возвращает выдачу по тем же параметрам', async () => {
    vi.useFakeTimers()
    vi.setSystemTime(duringDay)
    const trips = createDemoTrips(duringDay)
    const criteria = toSearchCriteria(getDefaultDraft(trips, duringDay))
    const search = createDemoSearch(trips, true)
    const first = expect(search(criteria, new AbortController().signal)).rejects.toThrow(
      'Демонстрационная ошибка',
    )
    await vi.runAllTimersAsync()
    await first

    const retry = expect(search(criteria, new AbortController().signal)).resolves.toEqual(
      filterTrips(trips, criteria, duringDay),
    )
    await vi.runAllTimersAsync()
    await retry
  })

  it('отменяет устаревший поиск и сохраняет разовую ошибку для актуального запроса', async () => {
    vi.useFakeTimers()
    vi.setSystemTime(duringDay)
    const trips = createDemoTrips(duringDay)
    const search = createDemoSearch(trips, true)
    const criteria = toSearchCriteria(getDefaultDraft(trips, duringDay))
    const obsolete = new AbortController()
    const previous = expect(search(criteria, obsolete.signal)).rejects.toMatchObject({
      name: 'AbortError',
    })
    obsolete.abort()

    const current = expect(
      search({ ...criteria, seats: 2 }, new AbortController().signal),
    ).rejects.toThrow('Демонстрационная ошибка')
    await vi.runAllTimersAsync()
    await Promise.all([previous, current])
  })
})

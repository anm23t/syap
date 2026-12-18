import { describe, expect, it } from 'vitest'
import { getVladivostokDate } from '../../shared/lib/vladivostok-date'
import { swapLocations, validateSearch } from './search-model'

const today = '2027-01-02'
const validDraft = {
  from: 'demo-station',
  to: 'demo-campus',
  date: today,
  seats: '1',
}

describe('форма поиска', () => {
  it('принимает разные точки, местную текущую дату и положительное число мест', () => {
    expect(validateSearch(validDraft, today)).toEqual({})
  })

  it('проверяет обе точки и запрещает совпадение', () => {
    expect(validateSearch({ ...validDraft, from: 'toString', to: '' }, today)).toHaveProperty(
      'from',
    )
    expect(validateSearch({ ...validDraft, from: 'toString', to: '' }, today)).toHaveProperty('to')
    expect(validateSearch({ ...validDraft, to: validDraft.from }, today)).toHaveProperty('to')
  })

  it.each(['', '2027-02-29', '2027-01-01'])('отклоняет недопустимую дату %j', (date) => {
    expect(validateSearch({ ...validDraft, date }, today)).toHaveProperty('date')
  })

  it.each(['', '0', '-1', '1.5', 'Infinity', '9007199254740992'])(
    'отклоняет недопустимое количество мест %j',
    (seats) => {
      expect(validateSearch({ ...validDraft, seats }, today)).toHaveProperty('seats')
    },
  )

  it('меняет направление, сохраняя дату и места', () => {
    const swapped = swapLocations(validDraft)
    expect(swapped).toEqual({ ...validDraft, from: validDraft.to, to: validDraft.from })
    expect(validateSearch(swapped, today)).toEqual({})
    expect(swapLocations(swapped)).toEqual(validDraft)
  })

  it('учитывает смену суток и года во Владивостоке до полуночи UTC', () => {
    expect(getVladivostokDate(new Date('2026-12-31T13:59:59Z'))).toBe('2026-12-31')
    expect(getVladivostokDate(new Date('2026-12-31T14:00:00Z'))).toBe('2027-01-01')
  })
})

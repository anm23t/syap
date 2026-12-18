import { demoLocations } from './demo-locations'

export interface SearchDraft {
  from: string
  to: string
  date: string
  seats: string
}

type SearchErrors = Partial<Record<keyof SearchDraft, string>>

export function swapLocations(draft: SearchDraft): SearchDraft {
  return { ...draft, from: draft.to, to: draft.from }
}

export function validateSearch(draft: SearchDraft, today: string): SearchErrors {
  const errors: SearchErrors = {}

  if (!Object.hasOwn(demoLocations, draft.from)) {
    errors.from = 'Выберите точку отправления.'
  }

  if (!Object.hasOwn(demoLocations, draft.to)) {
    errors.to = 'Выберите точку назначения.'
  } else if (draft.from === draft.to) {
    errors.to = 'Выберите точку, отличную от точки отправления.'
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
  if (!Number.isSafeInteger(seats) || seats < 1) {
    errors.seats = 'Укажите целое число от 1.'
  }

  return errors
}

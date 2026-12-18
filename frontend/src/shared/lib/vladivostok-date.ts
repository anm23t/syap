const vladivostokTimeZone = 'Asia/Vladivostok'

const localDay = new Intl.DateTimeFormat('sv-SE', {
  timeZone: vladivostokTimeZone,
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
})

const displayDay = new Intl.DateTimeFormat('ru-RU', {
  timeZone: 'UTC',
  year: 'numeric',
  month: 'long',
  day: 'numeric',
})

export function getVladivostokDate(now = new Date()) {
  return localDay.format(now)
}

export function formatSearchDate(date: string) {
  return displayDay.format(new Date(date))
}

const localTime = new Intl.DateTimeFormat('ru-RU', {
  timeZone: vladivostokTimeZone,
  hour: '2-digit',
  minute: '2-digit',
  hourCycle: 'h23',
})

export function getVladivostokTime(instant: Date) {
  return localTime.format(instant)
}

export function getNextCalendarDate(date: string) {
  const day = new Date(date)
  day.setUTCDate(day.getUTCDate() + 1)
  return day.toISOString().slice(0, 10)
}

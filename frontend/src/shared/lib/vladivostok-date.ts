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

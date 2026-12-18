import type { GuestTestContext, Page } from '../../frontend/tests/playwright-context'
import { registerResponsiveTests } from './responsive'

const day = '2026-12-31'
const tomorrow = '2027-01-01'

async function openSearch(page: Page, utcTime = '00:00:00', path = '/') {
  await page.clock.setFixedTime(new Date(`${day}T${utcTime}Z`))
  await page.goto(path)
}

export function registerGuestTests({ test, expect }: GuestTestContext) {
  test('поздним вечером показывает только оставшуюся сегодня поездку Владивостока', async ({
    page,
  }) => {
    await openSearch(page, '13:25:00')
    await expect(page.getByText('Деморежим.')).toBeVisible()
    await expect(page.getByLabel('Дата поездки')).toHaveValue(day)
    await expect(page.getByRole('status')).toHaveText('1 поездка')
    await expect(page.getByRole('article')).toHaveCount(1)
    await expect(page.getByRole('article').locator('time')).toHaveText('23:30')
  })

  test('после последнего отправления выбирает завтра по Владивостоку при другом часовом поясе браузера', async ({
    page,
  }) => {
    await openSearch(page, '13:55:00')
    expect(await page.evaluate(() => Intl.DateTimeFormat().resolvedOptions().timeZone)).toBe(
      'America/Los_Angeles',
    )
    await expect(page.getByLabel('Дата поездки')).toHaveValue(tomorrow)
    await expect(page.getByRole('status')).toHaveText('3 поездки')
    await expect(page.getByRole('article').locator('time')).toHaveText(['08:15', '10:40', '18:20'])
    const results = page.getByRole('region', { name: 'Поездки' })
    await expect(results.locator('time').first()).toHaveAttribute('datetime', tomorrow)
  })

  test('разворот маршрута и выбор новой точки меняют выдачу только после поиска', async ({
    page,
  }) => {
    await openSearch(page)
    await expect(page.getByRole('status')).toHaveText('5 поездок')
    const from = page.getByLabel('Откуда', { exact: true })
    const to = page.getByLabel('Куда', { exact: true })
    const search = page.getByRole('button', { name: 'Найти', exact: true })

    await page.getByRole('button', { name: 'Поменять точки местами' }).click()
    await expect(from.locator('option:checked')).toHaveText('Кампус ДВФУ')
    await expect(to.locator('option:checked')).toHaveText('Ж/д вокзал')
    await expect(page.getByRole('status')).toHaveText('5 поездок')
    await search.click()
    await expect(page.getByRole('article').locator('time')).toHaveText(['13:10', '23:40'])

    await from.selectOption({ label: 'Семёновская' })
    await to.selectOption({ label: 'Кампус ДВФУ' })
    await search.click()
    await expect(page.getByRole('status')).toHaveText('1 поездка')
    await expect(page.getByRole('article')).toHaveAccessibleName(/Семёновская.*Кампус ДВФУ/)
    await expect(page.getByRole('article').locator('time')).toHaveText('20:15')
  })

  test('проверяет одинаковые точки, прошедшую дату, места и дополнительные фильтры', async ({
    page,
  }) => {
    await openSearch(page)
    await expect(page.getByRole('status')).toHaveText('5 поездок')

    const to = page.getByLabel('Куда', { exact: true })
    const date = page.getByLabel('Дата поездки')
    const seats = page.getByLabel('Места', { exact: true })
    await to.selectOption({ label: 'Ж/д вокзал' })
    await date.fill('2026-12-30')
    await seats.fill('0')
    await page.getByRole('button', { name: 'Найти', exact: true }).click()
    await expect(to).toBeFocused()
    await expect(to).toHaveAccessibleDescription('Выберите другую точку назначения.')
    await expect(date).toHaveAccessibleDescription(/Выберите сегодня или более позднюю дату/)
    await expect(seats).toHaveAccessibleDescription('Укажите целое число от 1.')

    await to.selectOption({ label: 'Кампус ДВФУ' })
    await date.fill(day)
    await seats.fill('1')
    await page.getByRole('button', { name: 'Фильтры', exact: true }).click()
    await page.getByLabel('Выезд с', { exact: true }).fill('21:00')
    const latest = page.getByLabel('Выезд до', { exact: true })
    await latest.fill('18:00')
    const price = page.getByLabel('Цена за место до, ₽', { exact: true })
    await price.fill('1e3')
    await page.getByRole('button', { name: 'Применить фильтры' }).click()
    await expect(latest).toBeFocused()
    await expect(latest).toHaveAccessibleDescription(
      'Конец интервала должен быть не раньше начала.',
    )
    await expect(price).toHaveAccessibleDescription('Укажите целое число рублей от 0.')
    await expect(page.getByRole('status')).toHaveText('5 поездок')
  })

  test('гость фильтрует по району, времени, цене, местам и читает детали', async ({ page }) => {
    await openSearch(page)
    await page.getByLabel('Откуда', { exact: true }).selectOption({ label: 'Центр' })
    await page.getByRole('button', { name: 'Фильтры', exact: true }).click()
    await page.getByLabel('Выезд с', { exact: true }).fill('20:15')
    await page.getByLabel('Выезд до', { exact: true }).fill('21:50')
    await page.getByLabel('Цена за место от, ₽', { exact: true }).fill('180')
    await page.getByLabel('Цена за место до, ₽', { exact: true }).fill('220')
    const seats = page.getByLabel('Места', { exact: true })
    await seats.fill('2')
    const apply = page.getByRole('button', { name: 'Применить фильтры' })
    await apply.click()
    await expect(page.getByRole('article').locator('time')).toHaveText(['20:15', '21:50'])

    const trip = page.getByRole('article', { name: /Семёновская.*Кампус ДВФУ/ })
    await expect(trip.getByText('180 ₽', { exact: true })).toBeVisible()
    await expect(trip.getByText('360 ₽', { exact: true })).toBeVisible()
    await expect(trip.getByText('за 2 места', { exact: true })).toBeVisible()
    await expect(trip.getByText('Свободно 2 места')).toBeVisible()
    const address = trip.getByText(/пос\. Аякс, 10/)
    await expect(address).not.toBeVisible()
    await trip.getByText('Адреса и условия', { exact: true }).click()
    await expect(address).toBeVisible()
    await expect(trip.getByText(/остановка «Семёновская», ул\. Алеутская/)).toBeVisible()
    await expect(trip.getByText(/Водитель подтверждает заявку целиком/)).toBeVisible()
    await expect(trip.getByRole('button', { name: /Забронировать|Отправить заявку/ })).toHaveCount(
      0,
    )

    await seats.fill('3')
    await apply.click()
    await expect(page.getByRole('article').locator('time')).toHaveText(['21:50'])
    await page.getByRole('button', { name: 'Сбросить фильтры' }).click()
    await expect(seats).toHaveValue('1')
    await expect(page.getByLabel('Цена за место до, ₽', { exact: true })).toHaveValue('')
    await expect(page.getByRole('article').locator('time')).toHaveText([
      '11:20',
      '15:40',
      '18:30',
      '20:15',
      '21:50',
      '23:30',
    ])
  })

  test('восстанавливает маршрут из пустой выдачи', async ({ page }) => {
    await openSearch(page)
    const seats = page.getByLabel('Места', { exact: true })
    await seats.fill('99')
    await page.getByRole('button', { name: 'Найти', exact: true }).click()
    await expect(
      page.getByRole('heading', { name: 'По этим параметрам поездок нет' }),
    ).toBeVisible()
    await expect(page.getByRole('article')).toHaveCount(0)
    await page.getByRole('button', { name: 'Вернуться к примеру' }).click()
    await expect(seats).toHaveValue('1')
    await expect(page.getByRole('status')).toHaveText('5 поездок')
  })

  test('показывает загрузку, одну демонстрационную ошибку и успешный повтор', async ({ page }) => {
    await page.clock.install({ time: new Date(`${day}T00:00:00Z`) })
    await page.clock.pauseAt(new Date(`${day}T00:01:00Z`))
    await page.goto('/?demo=error')
    await expect(page.getByRole('status')).toHaveText('Ищем поездки…')
    await expect(page.getByRole('article')).toHaveCount(0)
    await page.clock.runFor(500)
    await expect(page.getByRole('heading', { name: 'Не удалось загрузить поездки' })).toBeVisible()

    await page.getByRole('button', { name: 'Повторить поиск' }).click()
    await expect(page.getByRole('status')).toHaveText('Ищем поездки…')
    await page.clock.runFor(500)
    await expect(page.getByRole('status')).toHaveText('5 поездок')
    await expect(page.getByRole('button', { name: 'Повторить поиск' })).toHaveCount(0)
  })

  test('клавиатурой открывает справку, возвращается к поиску и восстанавливается после неизвестного URL', async ({
    page,
  }) => {
    await openSearch(page)
    await page.keyboard.press('Tab')
    await expect(page.getByRole('link', { name: 'Перейти к содержимому' })).toBeFocused()
    await page.keyboard.press('Enter')
    await expect(page.getByRole('main')).toBeFocused()

    const how = page.getByRole('link', { name: 'Как это работает' })
    await how.focus()
    await page.keyboard.press('Enter')
    await expect(page.getByRole('heading', { name: 'Как это работает', level: 1 })).toBeVisible()
    await expect(how).toHaveAttribute('aria-current', 'page')
    await expect(page.getByRole('main')).toBeFocused()
    await page.keyboard.press('Tab')
    await expect(page.getByRole('link', { name: 'К форме поиска' })).toBeFocused()
    await page.keyboard.press('Enter')
    await expect(page.getByRole('link', { name: 'Поиск', exact: true })).toHaveAttribute(
      'aria-current',
      'page',
    )

    await page.goto('/unknown')
    await expect(page.getByRole('heading', { name: 'Страница не найдена' })).toBeVisible()
    await page.getByRole('link', { name: 'Вернуться к поиску' }).press('Enter')
    await expect(page.getByRole('heading', { name: 'Попутчики во Владивостоке' })).toBeVisible()
  })

  registerResponsiveTests({ test, expect })
}

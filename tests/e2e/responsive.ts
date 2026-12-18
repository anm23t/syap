import type { GuestTestContext, Page } from '../../frontend/tests/playwright-context'

async function openAtWidth(page: Page, width: number) {
  await page.setViewportSize({ width, height: 850 })
  await page.clock.setFixedTime(new Date('2026-12-31T00:00:00Z'))
  await page.goto('/')
}

export function registerResponsiveTests({ test, expect }: GuestTestContext) {
  test('на телефоне валидная отправка переводит фокус к выдаче и сохраняет его после загрузки', async ({
    page,
  }) => {
    await openAtWidth(page, 375)
    const heading = page.getByRole('heading', { name: 'Поездки', exact: true })
    await expect(page.getByRole('status')).toHaveText('5 поездок')
    await expect(heading).not.toBeFocused()
    expect(await page.evaluate(() => window.scrollY)).toBe(0)

    const seats = page.getByLabel('Места', { exact: true })
    const search = page.getByRole('button', { name: 'Найти', exact: true })
    await seats.fill('0')
    await search.click()
    await expect(seats).toBeFocused()

    await seats.fill('2')
    await search.click()
    await expect(heading).toBeFocused()
    await expect(heading).toBeInViewport()
    await expect(page.getByRole('status')).toHaveText('4 поездки')
    await expect(heading).toBeFocused()

    await page.getByRole('button', { name: 'Фильтры', exact: true }).click()
    await page.getByLabel('Цена за место до, ₽', { exact: true }).fill('150')
    await page.getByRole('button', { name: 'Применить фильтры' }).click()
    await expect(heading).toBeFocused()
    await expect(heading).toBeInViewport()
    await expect(page.getByRole('status')).toHaveText('1 поездка')
    await expect(heading).toBeFocused()
  })

  for (const width of [375, 390, 768, 1024, 1440, 1920]) {
    test(`форма, карточки и раскрытые детали не переполняют экран ${width} px`, async ({
      page,
    }) => {
      await openAtWidth(page, width)
      await expect(page.getByRole('status')).toHaveText('5 поездок')
      await page.getByRole('button', { name: 'Фильтры', exact: true }).click()
      const card = page.getByRole('article').first()
      await card.getByText('Адреса и условия', { exact: true }).click()
      await expect(card.getByText(/Водитель подтверждает заявку целиком/)).toBeVisible()

      const overflow = await page.evaluate(() => {
        const { documentElement, body } = document
        return Math.max(documentElement.scrollWidth, body.scrollWidth) - documentElement.clientWidth
      })
      expect(overflow).toBeLessThanOrEqual(0)
    })
  }
}

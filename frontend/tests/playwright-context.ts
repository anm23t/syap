import type { expect, test } from '@playwright/test'

export type { Page } from '@playwright/test'

export interface GuestTestContext {
  test: typeof test
  expect: typeof expect
}

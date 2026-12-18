import { expect, test } from '@playwright/test'
import { registerGuestTests } from '../../tests/e2e/guest-search'

test.use({ baseURL: process.env.SYAP_E2E_URL })
registerGuestTests({ test, expect })

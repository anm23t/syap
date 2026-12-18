import { defineConfig } from '@playwright/test'

export default defineConfig({
  testDir: './tests',
  testMatch: '**/*.pw.ts',
  outputDir: './test-results',
  forbidOnly: Boolean(process.env.CI),
  use: {
    browserName: 'chromium',
    locale: 'ru-RU',
    timezoneId: 'America/Los_Angeles',
    viewport: { width: 1280, height: 900 },
    trace: 'retain-on-failure',
  },
  webServer: {
    name: 'F5 Vite preview',
    command: 'node tests/preview.ts',
    wait: { stdout: /SYAP_E2E_URL=(?<SYAP_E2E_URL>http:\/\/127\.0\.0\.1:\d+)\r?\n/ },
    reuseExistingServer: false,
    gracefulShutdown: { signal: 'SIGTERM', timeout: 5000 },
  },
})

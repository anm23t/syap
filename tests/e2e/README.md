# Гостевой поиск SYAP

Из каталога `frontend/` запустите команды с Node.js 22.x начиная с 22.22, 24.x или 26+, используя pnpm 11.25.0.

```bash
pnpm install --frozen-lockfile
pnpm exec playwright install --only-shell chromium
pnpm test:e2e
```

Playwright собирает приложение во временный каталог и запускает Vite preview на свободном порту `127.0.0.1`. Chromium использует часовой пояс `America/Los_Angeles`, а тесты фиксируют время для проверки местных суток Владивостока. Сценарии работают на демонстрационных данных F1.

При падении теста trace сохраняется в `frontend/test-results/`. Откройте его командой `pnpm exec playwright show-trace <путь-к-trace.zip>`.

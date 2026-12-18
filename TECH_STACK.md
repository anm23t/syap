# Согласованный стек

АРХ-01–55 приняты командой. Обозначения связаны с [решениями](ARCHITECTURE.md) и [распределением работ](AGENTS.md). Компоненты перечислены как план внедрения.

| АРХ | Область | Выбор и назначение |
|---|---|---|
| 01–02 | Исходники | GitHub Monorepo, верхний уровень по приложениям |
| 03–05 | Зависимости | Python с uv и uv.lock, Node.js с pnpm и pnpm-lock.yaml. Проверить совместимость стабильных версий, закрепить образы и зависимости. Учитывать отдельное окружение Airflow |
| 06–09 | Сервер | FastAPI, модульный монолит, Clean Architecture внутри модулей, публичные интерфейсы и события, core и shared |
| 10–12 | Прикладной код | Depends и ручная сборка, dataclasses, отдельные Use Cases |
| 13 | Идентификаторы | UUIDv7 при наличии совместимой реализации. При проблеме вынести альтернативу команде |
| 14–15 | Конфигурация и логи | Pydantic Settings, переменные окружения, .env.example, structlog с идентификатором запроса |
| 16–20 | Контракт | REST/JSON, Pydantic, OpenAPI, Swagger UI, RFC 9457, Orval |
| 21–26 | Доступ | Email, Argon2id, JWT, ротация refresh-токенов, сессии PostgreSQL, роли и владение |
| 27–28 | Интерфейс | React SPA, TypeScript, Vite, Tailwind CSS, упрощённый Feature-Sliced Design, React Router |
| 29–31 | Данные SPA | Zustand для клиентского состояния, TanStack Query для серверных данных, Axios для HTTP |
| 32–33 | Формы и UI | React Hook Form, Zod, shadcn/ui |
| 34 | По необходимости | Lucide React, date-fns, Sonner, Recharts, Motion, clsx, tailwind-merge |
| 35–42 | События | Apache Kafka, aiokafka, JSON, Transactional Outbox, отдельный Consumer, повторы и DLQ |
| 43–48 | Аналитика | PostgreSQL → Apache Airflow → ClickHouse, SQL, REST API, дашборд |
| 49–50 | Запуск | Docker, Compose, Nginx. MinIO для изображений требует подтверждения ресурсов. Adminer, Kafka UI и SQL-интерфейс ClickHouse опциональны. Redis пока не подключаем |
| 51 | Совместная работа | GitHub Actions, короткие ветки, Pull Request, Squash Merge, Conventional Commits. Рабочая ветка dev добавлена по решению команды |
| 52 | Тестирование | pytest, pytest-asyncio, HTTPX, Testcontainers, pytest-cov, Vitest, React Testing Library, Playwright, Faker |
| 53 | Проверки | Ruff и Ruff Format, mypy, ESLint, Prettier, tsc, pre-commit |
| 54–55 | Документация и команда | README, ADR, ER-диаграмма, схемы компонентов, событий, ETL и сценариев, материалы защиты. Три зоны ответственности |

## Ранее согласованный доступ к данным

PostgreSQL, SQLAlchemy 2.0 ORM для CRUD, Core и SQL для сложных запросов, asyncpg, Alembic. Проверять автогенерацию миграций, хранить их в Git и предусмотреть откат. Доменные сущности отделены от ORM. Repository и Unit of Work используют асинхронные интерфейсы. Конкурентное изменение мест защищает SELECT FOR UPDATE.

## Проверка совместимости до фиксации версий

Агент 1 проверяет Python, FastAPI и серверные зависимости с агентом 2. Агент 2 проверяет PostgreSQL, Kafka, ClickHouse и Airflow, включая драйверы. Агент 3 проверяет Node.js, React, Vite, Tailwind и генерацию клиента. Результат фиксируется в манифестах и lock-файлах после успешной сборки. Точные версии пока не выбраны.

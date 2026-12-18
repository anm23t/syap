# Целевая структура репозитория

Это карта будущих файлов. Создавайте каталоги вместе с первой реализацией. Сейчас в Git находятся документы и .gitignore. Владельцы путей указаны в [AGENTS.md](AGENTS.md).

```text
backend/
  src/
    core/
      config/                 настройки и переменные окружения
      database/               AsyncSession, подключение, реализация UoW
      dependencies/           сборка приложения и внедрение зависимостей
      logging/                формат логов и контекст запроса
      security/               хеширование и работа с токенами
    shared/
      domain/                 общие типы предметной области
      application/            общие интерфейсы, включая UoW
      exceptions/             базовые ошибки
    modules/
      auth/                   вход, обновление и отзыв сессий
      users/                  учётные записи и DriverProfile
      trips/                  публикация, поиск и доступность мест
      bookings/               бронирования и их жизненный цикл
      analytics/              чтение витрин для дашборда
    workers/
      outbox_publisher/       доставка событий из PostgreSQL
      kafka_consumer/         обработка и запись в журнал
    main.py                   точка входа FastAPI
  migrations/                 история Alembic
  tests/
    unit/                     изолированные проверки сценариев
    integration/              api/, database/ и events/
  alembic.ini                 конфигурация миграций
  pyproject.toml              зависимости и настройки проверок
  uv.lock                     закреплённые версии
  Dockerfile                  общий серверный образ
frontend/
  src/
    app/                      точка входа, провайдеры, маршруты
    pages/                    экраны
    widgets/                  составные блоки страниц
    features/                 действия пользователя
    entities/                 модели и отображение сущностей
    shared/                   UI, утилиты и api/generated/ для Orval
  public/                     статические ресурсы
  tests/                      проверки компонентов и клиента
  package.json                команды и зависимости
  pnpm-lock.yaml              точные версии
  tsconfig.json               настройки TypeScript
  vite.config.ts              настройки сборки
  Dockerfile                  сборка SPA
analytics/
  airflow/
    dags/                     расписание и зависимости задач
    etl/                      извлечение, очистка и загрузка
    Dockerfile                окружение Airflow
  clickhouse/
    migrations/               структура ClickHouse
    queries/                  аналитические SQL-запросы
    views/                    агрегированные витрины
  tests/                      сверка метрик и повторной загрузки
infrastructure/
  nginx/                      раздача SPA и проксирование API
  kafka/                      топики и конфигурация брокера
  postgres/                   начальная настройка сервера БД
  clickhouse/                 конфигурация сервера аналитики
contracts/
  openapi/                    экспорт схемы FastAPI и примеры
  events/                     версии схем Kafka и примеры
tests/e2e/                    сквозные сценарии Playwright
scripts/
  development/                команды разработчика
  seed/                       воспроизводимые тестовые данные
docs/
  architecture/               детали backend, frontend и окружения
  adr/                        контекст, решение и последствия
  diagrams/                   схемы компонентов и сценариев
  database/                   ER-диаграмма, ограничения, индексы
  api/                        примеры запросов и ответов
  events/                     каталог событий и правила доставки
  analytics/                  формулы и схема ETL
  defense/                    материалы участников для защиты
.github/workflows/            CI/CD
.env.example                  имена параметров без секретов
.pre-commit-config.yaml       локальные проверки
docker-compose.yml            запуск и профили
docker-compose.dev.yml        локальные переопределения
Makefile                      сокращения команд разработки
README.md                     точка входа и инструкция запуска
```

Модули vehicles, locations, reviews, notifications и admin добавляются в backend/src/modules/ после базового сценария по [правилам сервиса](PRODUCT.md). Каталог infrastructure/minio/ зависит от решения по хранению изображений.

## Шаблон функционального модуля

```text
trips/
  domain/
    entities/                 поездка и правила изменения мест
    value_objects/            значения с собственными ограничениями
    events/                   факты предметной области
    exceptions.py             ошибки бизнес-правил
  application/
    use_cases/                создание, получение, поиск и другие сценарии
    interfaces/               порты репозиториев и внешних зависимостей
    dto/                      вход и результат сценария
  infrastructure/
    persistence/              ORM-модели, мапперы, репозитории
    messaging/                преобразование событий и адаптеры
  presentation/
    router.py                 HTTP-маршруты
    schemas.py                входные и выходные схемы
    dependencies.py           подключение сценариев
```

Технические каталоги создаются по необходимости. Бизнес-правила остаются в домене. Транспортные схемы Kafka, схемы HTTP и модели БД меняются независимо через мапперы.

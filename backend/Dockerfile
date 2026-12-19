FROM python:3.14-slim AS base
WORKDIR /srv/backend
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PATH="/srv/backend/.venv/bin:$PATH"
RUN pip install --no-cache-dir uv==0.14.0
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --locked --no-dev --no-cache --no-install-project

FROM base AS tests
RUN uv sync --locked --no-cache --no-install-project
COPY backend/src ./src
COPY backend/tests ./tests
COPY backend/migrations ./migrations
COPY backend/alembic.ini ./
USER 10001
CMD ["python", "-m", "pytest", "-p", "no:cacheprovider", "-q", "tests/integration/database"]

FROM base AS runtime
COPY backend/src ./src
COPY backend/migrations ./migrations
COPY backend/alembic.ini ./
COPY frontend/legacy /srv/frontend/legacy
COPY analytics/clickhouse/queries /srv/analytics/clickhouse/queries
USER 10001
EXPOSE 8000
CMD ["sh", "-ec", "alembic upgrade head && exec uvicorn src.main:app --host 0.0.0.0 --port 8000 --no-access-log"]

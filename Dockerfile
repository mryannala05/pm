FROM node:22-alpine AS frontend-builder

WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM ghcr.io/astral-sh/uv:latest AS uv-bin

FROM python:3.12-slim AS runtime

COPY --from=uv-bin /uv /uvx /bin/
WORKDIR /app
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
COPY backend/app ./app
COPY --from=frontend-builder /frontend/out ./static

ENV PATH="/app/.venv/bin:$PATH" \
    STATIC_DIR="/app/static" \
    DATABASE_PATH="/app/data/kanban.sqlite3"

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

FROM node:24-alpine AS frontend
WORKDIR /frontend
COPY frontend/package.json frontend/pnpm-lock.yaml frontend/pnpm-workspace.yaml ./
# Install the pnpm version pinned in package.json "packageManager"
RUN npm install -g "$(node -p 'require("./package.json").packageManager')"
RUN --mount=type=cache,target=/pnpm-store pnpm install --frozen-lockfile --store-dir /pnpm-store
COPY frontend/ .
RUN pnpm build

# Builds the virtualenv; uv and its cache never reach the final image
FROM python:3.13-slim AS backend
COPY --from=ghcr.io/astral-sh/uv:0.11.17 /uv /bin/uv
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
COPY backend/pyproject.toml backend/uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen --no-dev --no-install-project

FROM python:3.13-slim
RUN useradd --system --no-create-home app
WORKDIR /app
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1 \
    ENVIRONMENT=production STATIC_DIR=/app/static WEB_CONCURRENCY=1
COPY --from=backend /app/.venv ./.venv
# pyproject.toml holds the `fastapi run` entrypoint ([tool.fastapi])
COPY backend/pyproject.toml backend/alembic.ini ./
COPY backend/migrations ./migrations
COPY backend/app ./app
COPY --from=frontend /frontend/dist ./static
# Files stay root-owned: the app only reads them
USER app
EXPOSE 5000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:5000/api/health', timeout=4)"]
# Migrations apply on every start: review them before tagging a release
CMD ["sh", "-c", "alembic upgrade head && exec fastapi run --port 5000 --workers $WEB_CONCURRENCY"]

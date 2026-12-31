# Usual commands. `make` lists them. Host targets need uv + pnpm; `dev*` targets only need Docker.
# Ports taken on the host? Pass them to any target: make dev FRONTEND_PORT=5174 API_PORT=5001
DC := docker compose -f docker-compose.dev.yml
BACKEND := cd backend &&
FRONTEND := cd frontend &&
IMAGE := $(shell echo $(notdir $(CURDIR)) | tr '[:upper:]' '[:lower:]'):local
IMAGE_PORT ?= 5080

.DEFAULT_GOAL := help
.PHONY: help setup install dev dev-down dev-logs dev-reset db psql api serve hooks hooks-remove web migrate migration \
	gen-api test lint lint-backend lint-frontend format check check-backend check-frontend \
	migrations-check audit update image image-run clean

help: ## List the commands
	@grep -hE '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F ':.*## ' '{printf "  \033[36m%-16s\033[0m %s\n", $$1, $$2}'
	@echo "  Ports taken? Add FRONTEND_PORT=5174 API_PORT=5001 to any target."

setup: ## First run after cloning: .env, dependencies, database, migrations
	@test -f .env || (cp .env.example .env && echo "Created .env from .env.example")
	$(MAKE) install migrate

install: ## Install backend and frontend dependencies on the host
	$(BACKEND) uv sync
	$(FRONTEND) pnpm install

# --- Everything in Docker -------------------------------------------------------------
dev: ## Run db + API + frontend in Docker with hot reload (http://localhost:5173)
	$(DC) up

dev-down: ## Stop the Docker dev stack (data is kept)
	$(DC) down

dev-logs: ## Follow the Docker dev stack logs
	$(DC) logs -f

dev-reset: ## Stop the dev stack and DELETE its volumes (database data, dependencies)
	@printf "Delete the dev database and dependency volumes? [y/N] " && read answer \
		&& [ "$$answer" = y ] || (echo "Cancelled." && exit 1)
	$(DC) down -v

# --- On the host (targets that need Postgres start it) --------------------------------
db: ## Start only Postgres in Docker (no-op if it is already running)
	$(DC) up -d --wait db

psql: db ## Open a psql shell on the dev database
	$(DC) exec db psql -U app app

api: ## Run the API on the host with reload (http://localhost:5000/api/docs)
	$(BACKEND) uv run fastapi dev --port 5000

serve: migrate ## Run the API without reload: terminals survive edits to backend/ (daily use)
	$(BACKEND) uv run uvicorn app.main:app --port 5000 --loop asyncio:SelectorEventLoop

hooks: ## Send Claude Code's events to the dashboard (edits ~/.claude/settings.json)
	$(BACKEND) uv run python -m app.features.events.install_hooks

hooks-remove: ## Remove the dashboard's hooks from ~/.claude/settings.json
	$(BACKEND) uv run python -m app.features.events.install_hooks --remove

web: ## Run the frontend on the host (http://localhost:5173)
	$(FRONTEND) pnpm dev

migrate: db ## Apply pending migrations
	$(BACKEND) uv run alembic upgrade head

migration: db ## Generate a migration from model changes: make migration m="add post table"
	@test -n "$(m)" || (echo 'Usage: make migration m="what changed"' && exit 1)
	$(BACKEND) uv run alembic revision --autogenerate -m "$(m)"

gen-api: ## Regenerate frontend API types from the running API
	$(FRONTEND) pnpm gen:api

# --- Quality ---------------------------------------------------------------------------
test: db ## Run backend tests; filter with t="-k health"
	$(BACKEND) uv run pytest $(t)

lint: lint-backend lint-frontend ## Lint and type-check both layers without changing files

lint-backend:
	$(BACKEND) uv run ruff format --check . && uv run ruff check . && uv run mypy app tests

lint-frontend:
	$(FRONTEND) pnpm lint

format: ## Format and auto-fix both layers
	$(BACKEND) uv run ruff format . && uv run ruff check --fix .
	$(FRONTEND) pnpm format

check: check-backend check-frontend ## Lint, types, tests, migrations, frontend build and bundle budget (CI also runs `make audit`)

check-backend: lint-backend test migrations-check ## Backend half of check (the Claude Stop hook runs one half)

check-frontend: lint-frontend ## Frontend half of check: lint, build, bundle budget
	$(FRONTEND) pnpm build && pnpm size

migrations-check: migrate ## Fail if the models changed without a migration
	$(BACKEND) uv run alembic check

audit: ## Check dependencies for known vulnerabilities, as CI does
	$(BACKEND) uv export --frozen --no-dev --no-emit-project | uvx pip-audit -r /dev/stdin --disable-pip
	$(FRONTEND) pnpm audit --audit-level high

update: ## Update dependencies within their version ranges, then run check and audit
	$(BACKEND) uv lock --upgrade && uv sync
	$(FRONTEND) pnpm update
	$(MAKE) check audit

image: ## Build the production Docker image
	docker build -t $(IMAGE) .

image-run: image db ## Run the production image against the dev database (http://localhost:5080, IMAGE_PORT=...)
	docker run --rm --name $(subst :,-,$(IMAGE)) -p $(IMAGE_PORT):5000 \
		--network "$$($(DC) ps db --format '{{.Networks}}')" \
		-e DATABASE_URL=postgresql://app:app@db:5432/app -e SECRET_KEY=local-smoke-test \
		$(IMAGE)

clean: ## Remove build output and caches (keeps dependencies and data)
	rm -rf frontend/dist backend/.pytest_cache backend/.ruff_cache backend/.mypy_cache
	find backend -name __pycache__ -type d -prune -exec rm -rf {} +

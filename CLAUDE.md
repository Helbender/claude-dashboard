# Project guidelines

Web app template: React SPA + FastAPI API, deployed as one Docker image.

## O projeto
Dashboard local e interativo para acompanhar o Claude Code a trabalhar num projeto: estatísticas de sessão, comandos, skills e plugins (os que existem e quando são usados) e um terminal com o `claude`, tudo no mesmo ecrã.

- Uso pessoal, só em `127.0.0.1`. Nunca publicar: o terminal dá acesso à máquina.
- A API e o frontend correm no host (`make serve`, `make web`), não em Docker, para acederem a `~/.claude`, às pastas dos projetos e ao `claude`.
- Tema sempre escuro, com laranja como cor principal (tokens `brand`).
- Lê o `plan.md`, trabalha só na fase atual e atualiza-o no fim.

- **Frontend** (`frontend/`): React 19, Vite, TypeScript, TanStack Router + Query, Chakra UI v3. Rules: `frontend/CLAUDE.md`
- **Backend** (`backend/`): Python 3.13, FastAPI, Pydantic, SQLAlchemy 2 (async), Alembic, PostgreSQL. Rules: `backend/CLAUDE.md`
- **Deploy**: `v*.*.*` tag → GitHub Actions builds the image → `ghcr.io/helbender/<repo>`; `docker compose up -d` on the server

## Commands

The `Makefile` wraps the usual commands (`make` lists them):

```bash
make dev                      # db + API + frontend in Docker, hot reload (docker-compose.dev.yml)
make setup                    # first run: .env, dependencies, Postgres, migrations (host)
make api                      # API on :5000, docs at /api/docs
make serve                    # API without reload: terminals survive backend edits
make hooks                    # send Claude Code events here (edits ~/.claude/settings.json)
make web                      # app on :5173, proxies /api
make migration m="..."        # autogenerate a migration from model changes
make gen-api                  # regenerate frontend API types (API running)
make test t="-k health"       # backend tests (targets that need Postgres start it)
make psql                     # database shell
```

Checks before saying something is done:

```bash
make format && make check     # ruff, mypy, pytest, migrations vs models, oxlint, prettier, build
make audit                    # dependency vulnerabilities, as CI checks them
```

Update dependencies with `make update` (within version ranges, then check + audit); commit the lockfiles.

## Rules

- Feature-based layout in both layers: code for a domain lives together in `features/<domain>/`.
- The API contract is the OpenAPI spec FastAPI generates from the Pydantic schemas. Frontend types come from `pnpm gen:api`, never hand-written copies of backend shapes.
- Schema changes only through Alembic migrations. Never edit a committed migration (a hook blocks it).
- Frontend package manager is pnpm (version pinned in `frontend/package.json` `packageManager`). Never use npm/yarn there or commit another lockfile.
- No secrets in code or in `.env.example`. `.env` is off limits (a hook blocks edits).
- No `console.log` / `print` debugging left in committed code.
- Conventional Commits: `feat(scope): ...`, `fix(scope): ...`.
- Before exploring the codebase by hand, check for `graphify-out/` and query the graph if it exists.

## AI tooling in this repo

| Need | Use |
|---|---|
| Product UI: dashboards, forms, app screens | `impeccable` skill (the `frontend` agent layers it) |
| Marketing surfaces: landing, pricing, site pages | `impeccable` first, then the `design-taste-frontend` pre-flight check |
| FastAPI code | `fastapi` skill (official): routers, dependencies, Pydantic, async |
| React code quality / UI review | `vercel-react-best-practices`, `web-design-guidelines` |
| See the page working | `playwright-cli` skill: open, click, screenshot. Always verify UI changes in a real browser |
| Up-to-date library docs | `context7` MCP; `chakra-ui` MCP for component props and examples |
| Build a feature end to end | `/feature <what>`: plan, tests first, implement, then a review loop with the `review-readability`, `review-performance` and `review-practices` agents (contract: `.claude/review/contract.md`). The Stop hook runs `make check` on the layers Claude changed. Guide: `docs/feature-workflow.md` |
| Review agents | `web-kit` plugin (always on); `web-kit-extras` (Stripe, i18n) enable per project in `.claude/settings.json` |

Third-party skills are pinned in `skills-lock.json`. Update them with `npx skills update -p`.
TanStack Router skills ship inside its npm packages: `pnpm install` links them into `frontend/.claude/skills/` (gitignored, approved in `frontend/pnpm-workspace.yaml`), so they update with the dependency.

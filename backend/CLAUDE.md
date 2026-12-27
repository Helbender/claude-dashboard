# Backend guidelines

Python 3.13 + FastAPI + Pydantic + SQLAlchemy 2 (async) + Alembic + PostgreSQL. See the root `CLAUDE.md` for project-wide rules.

## Layout

```
app/
  main.py              FastAPI(): lifespan, error handlers, api_router, SPA serving (Docker image)
  api.py               api_router (prefix /api): every feature router is included here, once
  models.py            imports each feature's models.py so Alembic autogenerate sees every table
  core/                infrastructure
    config.py          Settings (pydantic-settings): the only reader of env vars
    database.py        async engine, Base (naming conventions), get_session, SessionDep
    exceptions.py      AppError, NotFoundError, PermissionDeniedError + handlers
  shared/              code used by several features
    schemas.py         APISchema: base class of every Pydantic schema
  features/<domain>/
    router.py          APIRouter(prefix="/<domain>", tags=["<domain>"]): HTTP only, thin
    schemas.py         Pydantic request/response models: the API contract
    models.py          SQLAlchemy tables
    service.py         business logic + queries; takes an AsyncSession, never imports FastAPI
    dependencies.py    valid_<thing>_id: load a row, check ownership, else raise
    exceptions.py      <Thing>NotFound(NotFoundError), ...
    config.py          optional: settings only this feature reads
    constants.py       optional
    utils.py           optional: pure helpers
migrations/            Alembic (async env), versions named YYYY-MM-DD_slug.py
tests/
  conftest.py          test database, rolled-back session per test, async client
  helpers.py           types for fixtures (MaxQueries)
  features/<domain>/   test_router.py (through HTTP), test_service.py (service functions)
```

Create a file or folder only when the first piece of code needs it.

New feature:
1. `app/features/<domain>/` with `router.py`, `schemas.py`, and whatever else it needs.
2. Include its router in `app/api.py`.
3. If it has `models.py`, import it in `app/models.py`, then generate a migration.

Cross-feature imports are allowed through another feature's `service`, `dependencies`, `schemas`, or `exceptions`, imported by module name (`from app.features.users import service as users_service`). Never import another feature's router, and never create an import cycle. Code that several features need moves to `shared/`.

## API

- One function per HTTP operation. Declare the return type (`-> PostRead`); FastAPI validates, filters, and documents the response with it. Use `response_model=` only when the returned object differs from the public schema.
- Never return a SQLAlchemy model without a schema: the return type converts it (`APISchema` has `from_attributes`).
- Separate schemas per use: `PostCreate`, `PostUpdate`, `PostRead`. Schema class names become the frontend type names (`components["schemas"]["PostRead"]`).
- Parameters and dependencies use `Annotated`, with a reusable alias: `SessionDep`, `PostDep = Annotated[Post, Depends(valid_post_id)]`.
- Prefix, tags, and shared dependencies go on the `APIRouter`, not on `include_router`. Every router needs a tag: operation ids are `<tag>-<function name>`.
- Routes are `async def`. Anything blocking (a sync SDK, file work) goes in a plain `def` route or through `asyncer.asyncify`.
- Errors: raise a subclass of `AppError` from services and dependencies. Every error response is `{"message": "..."}` (validation errors add `errors`), which the frontend `http()` shows.
- The spec is `/api/openapi.json`; interactive docs are `/api/docs`. After changing a schema or route, run `pnpm gen:api` in `frontend/`.

## Data

- SQLAlchemy 2 async style: `await session.execute(select(Post).where(Post.owner_id == user.id))`, typed `Mapped[...]` columns.
- Services that write call `await session.commit()` themselves. Sessions use `expire_on_commit=False`, so objects stay readable after a commit. Load relationships explicitly (`selectinload`); lazy loading raises in async.
- Push joins, filters, and aggregation into SQL instead of Python loops.
- User-owned rows: every query filters by the owner. An id from the client is checked in a `dependencies.py` function that raises `NotFoundError` when the row is missing or belongs to someone else.
- Table names: singular snake_case (`post`, `post_like`), `_at` for datetimes, `_date` for dates. Constraint names come from the naming convention on `Base`.
- Schema change: edit the model, `make migration m="add post table"`, read the generated file, then `make migrate`. Migrations must be reversible. The container applies them on start.

## Config

- Read env vars only through `settings` from `app.core.config`. Adding one: a typed field on `Settings` (or a feature's own `config.py`), plus a placeholder line in the root `.env.example` if it has no safe default.
- `ENVIRONMENT=production` (set in the Docker image) refuses to start without a real `SECRET_KEY`.

## Code

- Type hints everywhere; mypy (with the pydantic plugin) must pass. Ruff formats and lints (100 cols, includes the FastAPI and async rules).
- Tests run against Postgres: `make test` starts it (`t="-k name"` filters). Each test gets a fresh schema inside a rolled-back transaction in the `<db>_test` database. Write tests as `async def` (no marker needed) with the `client` or `session` fixture. Never call external services; override the dependency (`app.dependency_overrides`) or mock at the boundary.
- Query counts: every endpoint that lists rows or loads related rows gets a test that wraps the request in `with max_queries(n):` (fixture in `tests/conftest.py`, type `MaxQueries` from `tests.helpers`). Seed several rows first: an N+1 query only shows with more than one. `n` is the fixed number the endpoint needs, not a count that grows with the rows.

import asyncio
import inspect
from collections.abc import AsyncIterator, Iterator
from contextlib import contextmanager
from typing import Any

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine, event, make_url, text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import settings
from app.core.database import get_session
from app.main import app
from app.models import Base
from tests.helpers import MaxQueries

DATABASE_URL = make_url(settings.database_url)
TEST_DATABASE_URL = DATABASE_URL.set(database=f"{DATABASE_URL.database}_test")


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    # Every `async def test_...` runs on anyio without a per-test marker
    for item in items:
        if inspect.iscoroutinefunction(getattr(item, "function", None)):
            item.add_marker(pytest.mark.anyio)


@pytest.fixture(scope="session")
def anyio_backend() -> tuple[str, dict[str, Any]]:
    # psycopg async needs a selector loop; Windows defaults to the proactor one
    return "asyncio", {"loop_factory": asyncio.SelectorEventLoop}


@pytest.fixture(scope="session", autouse=True)
def _test_database() -> None:
    """Create `<db>_test` next to the dev database once; it is never dropped."""
    admin = create_engine(DATABASE_URL.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        name = TEST_DATABASE_URL.database
        if not conn.scalar(text("SELECT 1 FROM pg_database WHERE datname = :n"), {"n": name}):
            conn.execute(text(f'CREATE DATABASE "{name}"'))
    admin.dispose()


@pytest.fixture
async def session() -> AsyncIterator[AsyncSession]:
    """Tables are created inside a transaction that is rolled back: every test starts empty."""
    engine = create_async_engine(TEST_DATABASE_URL, poolclass=NullPool)
    async with engine.connect() as conn:
        transaction = await conn.begin()
        await conn.run_sync(Base.metadata.create_all)
        async with AsyncSession(
            bind=conn, expire_on_commit=False, join_transaction_mode="create_savepoint"
        ) as session:
            yield session
        await transaction.rollback()
    await engine.dispose()


# The test session wraps each commit in a savepoint: those statements are not the code's queries
_SAVEPOINT_PREFIXES = ("SAVEPOINT", "RELEASE SAVEPOINT", "ROLLBACK TO SAVEPOINT")


@pytest.fixture
def max_queries(session: AsyncSession) -> MaxQueries:
    """Fail when the block runs more than `limit` SQL statements: catches N+1 queries.

    with max_queries(2):
        await client.get("/api/posts")
    """
    engine = session.get_bind().engine

    @contextmanager
    def limit_queries(limit: int) -> Iterator[list[str]]:
        statements: list[str] = []

        def record(_conn: Any, _cursor: Any, statement: str, *_args: Any) -> None:
            if not statement.lstrip().upper().startswith(_SAVEPOINT_PREFIXES):
                statements.append(statement)

        event.listen(engine, "before_cursor_execute", record)
        try:
            yield statements
        finally:
            event.remove(engine, "before_cursor_execute", record)
        if len(statements) > limit:
            listing = "\n".join(f"{i}. {s.strip()[:200]}" for i, s in enumerate(statements, 1))
            raise AssertionError(
                f"Expected at most {limit} SQL statements, ran {len(statements)}:\n{listing}"
            )

    return limit_queries


@pytest.fixture
async def client(session: AsyncSession) -> AsyncIterator[AsyncClient]:
    app.dependency_overrides[get_session] = lambda: session
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://localhost") as client:
        yield client
    app.dependency_overrides.clear()

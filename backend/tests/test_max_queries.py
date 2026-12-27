import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from tests.helpers import MaxQueries


async def test_counts_statements_within_limit(
    session: AsyncSession, max_queries: MaxQueries
) -> None:
    with max_queries(2) as statements:
        await session.execute(text("SELECT 1"))
        await session.execute(text("SELECT 2"))
    assert statements == ["SELECT 1", "SELECT 2"]


async def test_fails_over_limit_and_lists_statements(
    session: AsyncSession, max_queries: MaxQueries
) -> None:
    with pytest.raises(AssertionError, match=r"at most 1 SQL statements, ran 2:\n1\. SELECT 1"):
        with max_queries(1):
            await session.execute(text("SELECT 1"))
            await session.execute(text("SELECT 2"))


async def test_ignores_test_savepoints(session: AsyncSession, max_queries: MaxQueries) -> None:
    with max_queries(1):
        await session.execute(text("SELECT 1"))
        await session.commit()

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.health.schemas import Health


async def check(session: AsyncSession) -> Health:
    """Fails with a database error (503) if Postgres is unreachable."""
    await session.execute(text("SELECT 1"))
    return Health(status="ok")

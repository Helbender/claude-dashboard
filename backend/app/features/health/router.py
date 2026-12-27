from fastapi import APIRouter

from app.core.database import SessionDep
from app.features.health import service
from app.features.health.schemas import Health

router = APIRouter(prefix="/health", tags=["health"])


@router.get("")
async def get_health(session: SessionDep) -> Health:
    return await service.check(session)

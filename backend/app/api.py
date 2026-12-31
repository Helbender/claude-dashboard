from fastapi import APIRouter

from app.features.changes.router import router as changes_router
from app.features.events.router import router as events_router
from app.features.events.router import ws_router as events_ws_router
from app.features.health.router import router as health_router
from app.features.inventory.router import router as inventory_router
from app.features.terminal.router import router as terminal_router
from app.features.terminal.router import ws_router as terminal_ws_router

# Every feature router is registered here, once
api_router = APIRouter(prefix="/api")
api_router.include_router(health_router)
api_router.include_router(events_router)
api_router.include_router(events_ws_router)
api_router.include_router(inventory_router)
api_router.include_router(changes_router)
api_router.include_router(terminal_router)
api_router.include_router(terminal_ws_router)

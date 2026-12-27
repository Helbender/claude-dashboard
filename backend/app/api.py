from fastapi import APIRouter

from app.features.health.router import router as health_router

# Every feature router is registered here, once
api_router = APIRouter(prefix="/api")
api_router.include_router(health_router)

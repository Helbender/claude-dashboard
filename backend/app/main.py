from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.routing import APIRoute

from app.api import api_router
from app.core.config import settings
from app.core.database import engine
from app.core.exceptions import register_exception_handlers


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    yield
    await engine.dispose()


def _operation_id(route: APIRoute) -> str:
    # "health-get_health" instead of "get_health_api_health_get"
    return f"{route.tags[0]}-{route.name}"


app = FastAPI(
    title="API",
    version="v1",
    openapi_url="/api/openapi.json",
    docs_url="/api/docs",
    redoc_url=None,
    lifespan=lifespan,
    generate_unique_id_function=_operation_id,
)
register_exception_handlers(app)
app.include_router(api_router)

# API routes win; other GETs from a browser get the SPA (index.html for client-side routes)
if settings.static_dir and settings.static_dir.is_dir():
    app.frontend("/", directory=settings.static_dir, fallback="index.html")

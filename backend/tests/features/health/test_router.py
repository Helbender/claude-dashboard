import socket

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core import database
from app.main import app
from tests.helpers import MaxQueries


async def test_health(client: AsyncClient, max_queries: MaxQueries) -> None:
    with max_queries(1):
        res = await client.get("/api/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


async def test_openapi_spec(client: AsyncClient) -> None:
    spec = (await client.get("/api/openapi.json")).json()
    assert "/api/health" in spec["paths"]
    assert "Health" in spec["components"]["schemas"]


async def test_errors_use_message_shape(client: AsyncClient) -> None:
    res = await client.get("/api/does-not-exist")
    assert res.status_code == 404
    assert res.json() == {"message": "Not Found"}


async def test_database_down(client: AsyncClient, monkeypatch: pytest.MonkeyPatch) -> None:
    with socket.socket() as unused:
        # Bound but not listening: nothing answers there
        unused.bind(("127.0.0.1", 0))
        url = database.engine.url.set(host="127.0.0.1", port=unused.getsockname()[1])
        engine = create_async_engine(url, connect_args={"connect_timeout": 2})
        monkeypatch.setattr(database, "SessionFactory", async_sessionmaker(engine))
        app.dependency_overrides.clear()
        res = await client.get("/api/health")
        await engine.dispose()
    assert res.status_code == 503
    assert res.json() == {"message": "Base de dados indisponível"}

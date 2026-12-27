from httpx import AsyncClient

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

"""健康检查 API 测试。"""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health_check(client: AsyncClient) -> None:
    response = await client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["code"] == 0
    assert body["data"]["status"] == "healthy"
    assert "trace_id" in body
    assert body["trace_id"] != ""


@pytest.mark.asyncio
async def test_health_check_has_trace_header(client: AsyncClient) -> None:
    response = await client.get("/health")
    assert "x-trace-id" in response.headers


@pytest.mark.integration
@pytest.mark.asyncio
async def test_readiness_check(client: AsyncClient) -> None:
    """需要 PostgreSQL 和 Redis 运行。"""
    response = await client.get("/ready")
    assert response.status_code == 200
    body = response.json()
    assert body["code"] == 0
    data = body["data"]
    assert data["service"] == "admin-service"
    assert data["database"] is True
    assert data["redis"] is True
    assert data["status"] == "ready"

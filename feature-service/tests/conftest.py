"""pytest 配置（复用 data-service conftest 逻辑）。"""

import os

import pytest
from httpx import ASGITransport, AsyncClient

os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://mlops:mlops123@localhost:5432/mlops")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")
os.environ.setdefault("MINIO_ENDPOINT", "localhost:9000")
os.environ.setdefault("MINIO_ACCESS_KEY", "mlops")
os.environ.setdefault("MINIO_SECRET_KEY", "mlops123456")
os.environ.setdefault("MINIO_BUCKET", "mlops")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-for-integration-tests")


@pytest.fixture(autouse=True)
async def reset_connections() -> None:
    from platform_common.database.session import close_db, reset_db
    from platform_common.utils.minio_client import reset_minio
    from platform_common.utils.redis_client import close_redis, reset_redis

    await close_db()
    await close_redis()
    reset_db()
    reset_redis()
    reset_minio()
    yield
    await close_db()
    await close_redis()
    reset_db()
    reset_redis()
    reset_minio()


@pytest.fixture
async def auth_token() -> str:
    from admin_service.app import create_app

    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/api/v1/auth/login",
            json={"username": "admin", "password": "Admin@123456"},
        )
        return resp.json()["data"]["access_token"]


@pytest.fixture
async def data_client(auth_token: str) -> AsyncClient:
    from data_service.app import create_app

    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport,
        base_url="http://test",
        headers={"Authorization": f"Bearer {auth_token}"},
    ) as ac:
        yield ac


@pytest.fixture
async def feature_client(auth_token: str) -> AsyncClient:
    from feature_service.app import create_app

    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport,
        base_url="http://test",
        headers={"Authorization": f"Bearer {auth_token}"},
    ) as ac:
        yield ac

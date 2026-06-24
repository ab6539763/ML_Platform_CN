"""pytest 全局配置与 fixtures。"""

import os

import pytest
from httpx import ASGITransport, AsyncClient

# 测试环境变量
os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://mlops:mlops123@localhost:5432/mlops")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-for-integration-tests")
os.environ.setdefault("DEBUG", "false")


@pytest.fixture(autouse=True)
async def reset_connections() -> None:
    """每个测试前重置数据库和 Redis 连接，避免事件循环冲突。"""
    from platform_common.database.session import close_db, reset_db
    from platform_common.utils.redis_client import close_redis, reset_redis

    await close_db()
    await close_redis()
    reset_db()
    reset_redis()
    yield
    await close_db()
    await close_redis()
    reset_db()
    reset_redis()


@pytest.fixture
async def client() -> AsyncClient:
    """创建测试 HTTP 客户端。"""
    from admin_service.app import create_app

    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

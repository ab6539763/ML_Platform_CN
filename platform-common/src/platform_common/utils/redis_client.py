"""Redis 客户端封装。"""

from redis import asyncio as aioredis

from platform_common.config.settings import Settings, get_settings

_redis_client: aioredis.Redis | None = None  # type: ignore[type-arg]


async def get_redis(settings: Settings | None = None) -> aioredis.Redis:  # type: ignore[type-arg]
    """获取 Redis 异步客户端单例。"""
    global _redis_client
    if _redis_client is None:
        settings = settings or get_settings()
        _redis_client = aioredis.from_url(
            settings.redis_url,
            encoding="utf-8",
            decode_responses=True,
        )
    return _redis_client


async def close_redis() -> None:
    """关闭 Redis 连接。"""
    global _redis_client
    if _redis_client is not None:
        await _redis_client.aclose()
        _redis_client = None


def reset_redis() -> None:
    """重置 Redis 客户端（测试用）。"""
    global _redis_client
    _redis_client = None


async def check_redis_health(settings: Settings | None = None) -> bool:
    """检查 Redis 连通性。"""
    try:
        client = await get_redis(settings)
        return bool(await client.ping())
    except Exception:
        return False

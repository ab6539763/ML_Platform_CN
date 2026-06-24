"""健康检查 API。"""

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from platform_common.config.settings import Settings, get_settings
from platform_common.database.session import get_async_session
from platform_common.middleware.trace import get_trace_id
from platform_common.schemas.response import ApiResponse
from platform_common.utils.redis_client import check_redis_health

router = APIRouter(tags=["健康检查"])


@router.get("/health", summary="存活探针")
async def health_check() -> ApiResponse[dict[str, str]]:
    """基础存活检查，不依赖外部服务。"""
    return ApiResponse.success(
        data={"status": "healthy", "service": "admin-service"},
        trace_id=get_trace_id(),
    )


@router.get("/ready", summary="就绪探针")
async def readiness_check(
    session: AsyncSession = Depends(get_async_session),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[dict[str, object]]:
    """检查数据库与 Redis 连通性。"""
    checks: dict[str, object] = {
        "service": "admin-service",
        "database": False,
        "redis": False,
    }

    try:
        result = await session.execute(text("SELECT 1"))
        checks["database"] = result.scalar() == 1
    except Exception as exc:
        checks["database_error"] = str(exc)

    checks["redis"] = await check_redis_health(settings)

    all_ready = checks["database"] is True and checks["redis"] is True
    checks["status"] = "ready" if all_ready else "not_ready"

    return ApiResponse.success(data=checks, trace_id=get_trace_id())

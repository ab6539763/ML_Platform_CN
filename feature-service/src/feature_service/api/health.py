"""健康检查 API。"""

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from platform_common.config.settings import Settings, get_settings
from platform_common.database.session import get_async_session
from platform_common.middleware.trace import get_trace_id
from platform_common.schemas.response import ApiResponse
from platform_common.utils.minio_client import check_minio_health
from platform_common.utils.redis_client import check_redis_health

router = APIRouter(tags=["健康检查"])


@router.get("/health")
async def health_check() -> ApiResponse[dict[str, str]]:
    return ApiResponse.success(
        data={"status": "healthy", "service": "feature-service"},
        trace_id=get_trace_id(),
    )


@router.get("/ready")
async def readiness_check(
    session: AsyncSession = Depends(get_async_session),
    settings: Settings = Depends(get_settings),
) -> ApiResponse[dict[str, object]]:
    checks: dict[str, object] = {
        "service": "feature-service",
        "database": False,
        "redis": False,
        "minio": False,
    }
    try:
        result = await session.execute(text("SELECT 1"))
        checks["database"] = result.scalar() == 1
    except Exception as exc:
        checks["database_error"] = str(exc)
    checks["redis"] = await check_redis_health(settings)
    checks["minio"] = check_minio_health(settings)
    checks["status"] = (
        "ready" if all(checks[k] is True for k in ("database", "redis", "minio")) else "not_ready"
    )
    return ApiResponse.success(data=checks, trace_id=get_trace_id())

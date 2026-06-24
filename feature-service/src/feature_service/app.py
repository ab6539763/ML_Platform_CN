"""FastAPI 应用工厂。"""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from feature_service.api.health import router as health_router
from feature_service.api.pipelines import router as pipelines_router
from platform_common.config.settings import get_settings
from platform_common.database.session import close_db, init_db
from platform_common.middleware import (
    LoggingMiddleware,
    TraceMiddleware,
    register_exception_handlers,
)
from platform_common.utils.logging_setup import setup_logging
from platform_common.utils.minio_client import ensure_bucket
from platform_common.utils.redis_client import close_redis, get_redis


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    settings = get_settings()
    setup_logging(settings)
    await init_db(settings)
    await get_redis(settings)
    ensure_bucket(settings)
    yield
    await close_redis()
    await close_db()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="MLOps Feature Service",
        description="特征工程服务 — Pipeline DAG 编排与执行",
        version="0.3.0",
        docs_url="/docs" if settings.debug else None,
        redoc_url="/redoc" if settings.debug else None,
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"] if settings.is_dev else [],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(LoggingMiddleware)
    app.add_middleware(TraceMiddleware)
    register_exception_handlers(app)
    app.include_router(health_router)
    app.include_router(pipelines_router, prefix="/api/v1")
    return app

"""特征工程 API 路由。"""

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from feature_service.schemas.pipeline import (
    FeatureSetResponse,
    OperatorInfo,
    PipelineCreate,
    PipelineExecuteRequest,
    PipelineResponse,
    PipelineUpdate,
)
from feature_service.services.pipeline_service import PipelineService
from platform_common.database.session import get_async_session
from platform_common.middleware.trace import get_trace_id
from platform_common.schemas.pagination import PageParams, PageResult
from platform_common.schemas.response import ApiResponse
from platform_common.security.dependencies import CurrentUser, require_permissions

router = APIRouter(prefix="/features", tags=["特征工程"])


def _get_service(session: AsyncSession = Depends(get_async_session)) -> PipelineService:
    return PipelineService(session)


@router.get("/operators", summary="可用算子列表")
async def list_operators(
    current_user: CurrentUser = Depends(require_permissions("dataset:read")),
    service: PipelineService = Depends(_get_service),
) -> ApiResponse[list[OperatorInfo]]:
    result = service.get_operators()
    return ApiResponse.success(data=result, trace_id=get_trace_id())


@router.post("/pipelines", summary="创建 Pipeline")
async def create_pipeline(
    body: PipelineCreate,
    current_user: CurrentUser = Depends(require_permissions("dataset:write")),
    service: PipelineService = Depends(_get_service),
) -> ApiResponse[PipelineResponse]:
    result = await service.create_pipeline(current_user.tenant_id, current_user.id, body)
    return ApiResponse.success(data=result, trace_id=get_trace_id())


@router.get("/pipelines", summary="Pipeline 列表")
async def list_pipelines(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: CurrentUser = Depends(require_permissions("dataset:read")),
    service: PipelineService = Depends(_get_service),
) -> ApiResponse[PageResult[PipelineResponse]]:
    params = PageParams(page=page, page_size=page_size)
    result = await service.list_pipelines(current_user.tenant_id, params)
    return ApiResponse.success(data=result, trace_id=get_trace_id())


@router.get("/pipelines/{pipeline_id}", summary="Pipeline 详情")
async def get_pipeline(
    pipeline_id: UUID,
    current_user: CurrentUser = Depends(require_permissions("dataset:read")),
    service: PipelineService = Depends(_get_service),
) -> ApiResponse[PipelineResponse]:
    result = await service.get_pipeline(current_user.tenant_id, pipeline_id)
    return ApiResponse.success(data=result, trace_id=get_trace_id())


@router.put("/pipelines/{pipeline_id}", summary="更新 Pipeline")
async def update_pipeline(
    pipeline_id: UUID,
    body: PipelineUpdate,
    current_user: CurrentUser = Depends(require_permissions("dataset:write")),
    service: PipelineService = Depends(_get_service),
) -> ApiResponse[PipelineResponse]:
    result = await service.update_pipeline(current_user.tenant_id, pipeline_id, body)
    return ApiResponse.success(data=result, trace_id=get_trace_id())


@router.post("/pipelines/{pipeline_id}/execute", summary="执行 Pipeline")
async def execute_pipeline(
    pipeline_id: UUID,
    body: PipelineExecuteRequest,
    current_user: CurrentUser = Depends(require_permissions("dataset:write")),
    service: PipelineService = Depends(_get_service),
) -> ApiResponse[FeatureSetResponse]:
    result = await service.execute_pipeline(current_user.tenant_id, pipeline_id, body)
    return ApiResponse.success(data=result, trace_id=get_trace_id())


@router.get("/feature-sets", summary="特征集列表")
async def list_feature_sets(
    pipeline_id: UUID | None = None,
    current_user: CurrentUser = Depends(require_permissions("dataset:read")),
    service: PipelineService = Depends(_get_service),
) -> ApiResponse[list[FeatureSetResponse]]:
    result = await service.list_feature_sets(current_user.tenant_id, pipeline_id)
    return ApiResponse.success(data=result, trace_id=get_trace_id())


@router.get("/feature-sets/{feature_set_id}", summary="特征集详情")
async def get_feature_set(
    feature_set_id: UUID,
    current_user: CurrentUser = Depends(require_permissions("dataset:read")),
    service: PipelineService = Depends(_get_service),
) -> ApiResponse[FeatureSetResponse]:
    result = await service.get_feature_set(current_user.tenant_id, feature_set_id)
    return ApiResponse.success(data=result, trace_id=get_trace_id())

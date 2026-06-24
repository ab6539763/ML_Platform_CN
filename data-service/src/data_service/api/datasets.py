"""数据集 API 路由。"""

from uuid import UUID

from fastapi import APIRouter, Depends, File, Query, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from data_service.schemas.dataset import (
    DatasetCreate,
    DatasetPreviewResponse,
    DatasetResponse,
    DatasetVersionResponse,
    QualityReportResponse,
    StatisticsResponse,
)
from data_service.services.dataset_service import DatasetService
from platform_common.database.session import get_async_session
from platform_common.middleware.trace import get_trace_id
from platform_common.schemas.pagination import PageParams, PageResult
from platform_common.schemas.response import ApiResponse
from platform_common.security.dependencies import CurrentUser, require_permissions

router = APIRouter(prefix="/datasets", tags=["数据集管理"])


def _get_service(session: AsyncSession = Depends(get_async_session)) -> DatasetService:
    return DatasetService(session)


@router.post("", summary="创建数据集")
async def create_dataset(
    body: DatasetCreate,
    current_user: CurrentUser = Depends(require_permissions("dataset:write")),
    service: DatasetService = Depends(_get_service),
) -> ApiResponse[DatasetResponse]:
    result = await service.create_dataset(current_user.tenant_id, current_user.id, body)
    return ApiResponse.success(data=result, trace_id=get_trace_id())


@router.get("", summary="数据集列表")
async def list_datasets(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    project_id: UUID | None = None,
    current_user: CurrentUser = Depends(require_permissions("dataset:read")),
    service: DatasetService = Depends(_get_service),
) -> ApiResponse[PageResult[DatasetResponse]]:
    params = PageParams(page=page, page_size=page_size)
    result = await service.list_datasets(current_user.tenant_id, params, project_id)
    return ApiResponse.success(data=result, trace_id=get_trace_id())


@router.get("/{dataset_id}", summary="获取数据集详情")
async def get_dataset(
    dataset_id: UUID,
    current_user: CurrentUser = Depends(require_permissions("dataset:read")),
    service: DatasetService = Depends(_get_service),
) -> ApiResponse[DatasetResponse]:
    result = await service.get_dataset(current_user.tenant_id, dataset_id)
    return ApiResponse.success(data=result, trace_id=get_trace_id())


@router.delete("/{dataset_id}", summary="删除数据集")
async def delete_dataset(
    dataset_id: UUID,
    current_user: CurrentUser = Depends(require_permissions("dataset:write")),
    service: DatasetService = Depends(_get_service),
) -> ApiResponse[None]:
    await service.delete_dataset(current_user.tenant_id, dataset_id)
    return ApiResponse.success(message="删除成功", trace_id=get_trace_id())


@router.post("/{dataset_id}/versions", summary="上传数据集版本")
async def upload_version(
    dataset_id: UUID,
    file: UploadFile = File(...),
    version: str | None = None,
    current_user: CurrentUser = Depends(require_permissions("dataset:write")),
    service: DatasetService = Depends(_get_service),
) -> ApiResponse[DatasetVersionResponse]:
    content = await file.read()
    filename = file.filename or "data.csv"
    result = await service.upload_version(
        current_user.tenant_id,
        current_user.id,
        dataset_id,
        filename,
        content,
        version,
    )
    return ApiResponse.success(data=result, trace_id=get_trace_id())


@router.get("/{dataset_id}/versions", summary="版本列表")
async def list_versions(
    dataset_id: UUID,
    current_user: CurrentUser = Depends(require_permissions("dataset:read")),
    service: DatasetService = Depends(_get_service),
) -> ApiResponse[list[DatasetVersionResponse]]:
    result = await service.list_versions(current_user.tenant_id, dataset_id)
    return ApiResponse.success(data=result, trace_id=get_trace_id())


@router.get("/{dataset_id}/versions/{version_id}", summary="版本详情")
async def get_version(
    dataset_id: UUID,
    version_id: UUID,
    current_user: CurrentUser = Depends(require_permissions("dataset:read")),
    service: DatasetService = Depends(_get_service),
) -> ApiResponse[DatasetVersionResponse]:
    result = await service.get_version(current_user.tenant_id, dataset_id, version_id)
    return ApiResponse.success(data=result, trace_id=get_trace_id())


@router.get("/{dataset_id}/versions/{version_id}/preview", summary="数据预览")
async def preview_version(
    dataset_id: UUID,
    version_id: UUID,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: CurrentUser = Depends(require_permissions("dataset:read")),
    service: DatasetService = Depends(_get_service),
) -> ApiResponse[DatasetPreviewResponse]:
    result = await service.preview_version(
        current_user.tenant_id, dataset_id, version_id, page, page_size
    )
    return ApiResponse.success(data=result, trace_id=get_trace_id())


@router.get("/{dataset_id}/versions/{version_id}/statistics", summary="统计分析")
async def get_statistics(
    dataset_id: UUID,
    version_id: UUID,
    current_user: CurrentUser = Depends(require_permissions("dataset:read")),
    service: DatasetService = Depends(_get_service),
) -> ApiResponse[StatisticsResponse]:
    result = await service.get_statistics(current_user.tenant_id, dataset_id, version_id)
    return ApiResponse.success(data=result, trace_id=get_trace_id())


@router.get("/{dataset_id}/versions/{version_id}/quality-report", summary="质量报告")
async def get_quality_report(
    dataset_id: UUID,
    version_id: UUID,
    current_user: CurrentUser = Depends(require_permissions("dataset:read")),
    service: DatasetService = Depends(_get_service),
) -> ApiResponse[QualityReportResponse]:
    result = await service.get_quality_report(current_user.tenant_id, dataset_id, version_id)
    return ApiResponse.success(data=result, trace_id=get_trace_id())

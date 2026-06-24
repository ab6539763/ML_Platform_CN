"""数据集业务逻辑。"""

from uuid import UUID

from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from data_service.schemas.dataset import (
    DatasetCreate,
    DatasetPreviewResponse,
    DatasetResponse,
    DatasetVersionResponse,
    QualityReportResponse,
    StatisticsResponse,
)
from data_service.services.analysis_service import (
    generate_quality_report,
    preview_dataframe,
)
from platform_common.exceptions import ConflictError, NotFoundError, ValidationError
from platform_common.models.data import DataQualityReport, Dataset, DatasetVersion, Project
from platform_common.schemas.pagination import PageParams, PageResult
from platform_common.utils.dataframe_utils import (
    compute_checksum,
    detect_file_format,
    extract_schema,
    load_dataframe_from_bytes,
    load_dataframe_from_storage,
)
from platform_common.utils.minio_client import upload_bytes


class DatasetService:
    """数据集管理服务。"""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def _get_default_project(self, tenant_id: UUID) -> Project:
        stmt = select(Project).where(
            Project.tenant_id == tenant_id,
            Project.deleted_at.is_(None),
        )
        result = await self.session.execute(stmt)
        project = result.scalar_one_or_none()
        if project is None:
            raise NotFoundError("未找到默认项目，请先创建项目")
        return project

    async def create_dataset(
        self,
        tenant_id: UUID,
        user_id: UUID,
        data: DatasetCreate,
    ) -> DatasetResponse:
        project_id = data.project_id
        if project_id is None:
            project = await self._get_default_project(tenant_id)
            project_id = project.id
        else:
            stmt = select(Project).where(
                Project.id == project_id,
                Project.tenant_id == tenant_id,
                Project.deleted_at.is_(None),
            )
            result = await self.session.execute(stmt)
            if result.scalar_one_or_none() is None:
                raise NotFoundError("项目不存在")

        existing = await self.session.execute(
            select(Dataset).where(
                Dataset.project_id == project_id,
                Dataset.name == data.name,
                Dataset.deleted_at.is_(None),
            )
        )
        if existing.scalar_one_or_none() is not None:
            raise ConflictError(f"数据集名称已存在: {data.name}")

        dataset = Dataset(
            tenant_id=tenant_id,
            project_id=project_id,
            name=data.name,
            description=data.description,
            data_type=data.data_type,
            tags=data.tags,
            created_by=user_id,
        )
        self.session.add(dataset)
        await self.session.flush()
        return await self._to_dataset_response(dataset)

    async def list_datasets(
        self,
        tenant_id: UUID,
        params: PageParams,
        project_id: UUID | None = None,
    ) -> PageResult[DatasetResponse]:
        base = select(Dataset).where(
            Dataset.tenant_id == tenant_id,
            Dataset.deleted_at.is_(None),
        )
        if project_id:
            base = base.where(Dataset.project_id == project_id)

        count_stmt = select(func.count()).select_from(base.subquery())
        total = (await self.session.execute(count_stmt)).scalar() or 0

        stmt = (
            base.order_by(Dataset.created_at.desc())
            .offset(params.offset)
            .limit(params.page_size)
        )
        result = await self.session.execute(stmt)
        datasets = result.scalars().all()
        items = [await self._to_dataset_response(d) for d in datasets]
        return PageResult.create(items, total, params.page, params.page_size)

    async def get_dataset(self, tenant_id: UUID, dataset_id: UUID) -> DatasetResponse:
        dataset = await self._get_dataset_or_404(tenant_id, dataset_id)
        return await self._to_dataset_response(dataset)

    async def delete_dataset(self, tenant_id: UUID, dataset_id: UUID) -> None:
        from datetime import UTC, datetime

        dataset = await self._get_dataset_or_404(tenant_id, dataset_id)
        dataset.deleted_at = datetime.now(UTC)
        await self.session.flush()

    async def upload_version(
        self,
        tenant_id: UUID,
        user_id: UUID,
        dataset_id: UUID,
        filename: str,
        file_data: bytes,
        version: str | None = None,
    ) -> DatasetVersionResponse:
        dataset = await self._get_dataset_or_404(tenant_id, dataset_id)
        if dataset.data_type != "tabular":
            raise ValidationError("当前仅支持表格类数据集上传")

        file_format = detect_file_format(filename)
        if file_format == "folder":
            raise ValidationError("ZIP 文件夹上传将在后续版本支持")

        try:
            df = load_dataframe_from_bytes(file_data, file_format)
        except Exception as exc:
            raise ValidationError(f"文件解析失败: {exc}") from exc

        version_label = version or await self._next_version(dataset_id)
        checksum = compute_checksum(file_data)
        object_name = f"datasets/{tenant_id}/{dataset_id}/{version_label}/{filename}"
        storage_path = upload_bytes(object_name, file_data, _content_type(file_format))

        dataset_version = DatasetVersion(
            dataset_id=dataset_id,
            version=version_label,
            storage_path=storage_path,
            file_format=file_format,
            file_size_bytes=len(file_data),
            row_count=len(df),
            column_count=len(df.columns),
            schema_json=extract_schema(df),
            checksum=checksum,
            status="ready",
            created_by=user_id,
        )
        self.session.add(dataset_version)
        await self.session.flush()

        report_data = generate_quality_report(df)
        report = DataQualityReport(
            dataset_version_id=dataset_version.id,
            report_type="auto",
            summary=report_data["summary"],
            statistics=report_data["statistics"],
            correlation_matrix=report_data["correlation_matrix"],
            issues=report_data["issues"],
        )
        self.session.add(report)
        await self.session.flush()

        return DatasetVersionResponse.model_validate(dataset_version)

    async def list_versions(
        self,
        tenant_id: UUID,
        dataset_id: UUID,
    ) -> list[DatasetVersionResponse]:
        await self._get_dataset_or_404(tenant_id, dataset_id)
        stmt = (
            select(DatasetVersion)
            .where(DatasetVersion.dataset_id == dataset_id)
            .order_by(DatasetVersion.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return [DatasetVersionResponse.model_validate(v) for v in result.scalars().all()]

    async def get_version(
        self,
        tenant_id: UUID,
        dataset_id: UUID,
        version_id: UUID,
    ) -> DatasetVersionResponse:
        version = await self._get_version_or_404(tenant_id, dataset_id, version_id)
        return DatasetVersionResponse.model_validate(version)

    async def preview_version(
        self,
        tenant_id: UUID,
        dataset_id: UUID,
        version_id: UUID,
        page: int = 1,
        page_size: int = 20,
    ) -> DatasetPreviewResponse:
        version = await self._get_version_or_404(tenant_id, dataset_id, version_id)
        df = load_dataframe_from_storage(version.storage_path, version.file_format)
        data = preview_dataframe(df, page, page_size)
        return DatasetPreviewResponse(**data)

    async def get_statistics(
        self,
        tenant_id: UUID,
        dataset_id: UUID,
        version_id: UUID,
    ) -> StatisticsResponse:
        version = await self._get_version_or_404(tenant_id, dataset_id, version_id)
        df = load_dataframe_from_storage(version.storage_path, version.file_format)
        from data_service.services.analysis_service import compute_statistics

        stats = compute_statistics(df)
        return StatisticsResponse(
            row_count=stats["row_count"],
            column_count=stats["column_count"],
            missing_summary=stats["missing_summary"],
            numeric_stats=stats["numeric_stats"],
            categorical_stats=stats["categorical_stats"],
        )

    async def get_quality_report(
        self,
        tenant_id: UUID,
        dataset_id: UUID,
        version_id: UUID,
    ) -> QualityReportResponse:
        await self._get_version_or_404(tenant_id, dataset_id, version_id)
        stmt = (
            select(DataQualityReport)
            .where(DataQualityReport.dataset_version_id == version_id)
            .order_by(DataQualityReport.created_at.desc())
            .limit(1)
        )
        result = await self.session.execute(stmt)
        report = result.scalar_one_or_none()
        if report is None:
            raise NotFoundError("质量报告不存在")
        return QualityReportResponse.model_validate(report)

    async def _get_dataset_or_404(self, tenant_id: UUID, dataset_id: UUID) -> Dataset:
        stmt = select(Dataset).where(
            Dataset.id == dataset_id,
            Dataset.tenant_id == tenant_id,
            Dataset.deleted_at.is_(None),
        )
        result = await self.session.execute(stmt)
        dataset = result.scalar_one_or_none()
        if dataset is None:
            raise NotFoundError("数据集不存在")
        return dataset

    async def _get_version_or_404(
        self,
        tenant_id: UUID,
        dataset_id: UUID,
        version_id: UUID,
    ) -> DatasetVersion:
        await self._get_dataset_or_404(tenant_id, dataset_id)
        stmt = select(DatasetVersion).where(
            DatasetVersion.id == version_id,
            DatasetVersion.dataset_id == dataset_id,
        )
        result = await self.session.execute(stmt)
        version = result.scalar_one_or_none()
        if version is None:
            raise NotFoundError("数据集版本不存在")
        return version

    async def _next_version(self, dataset_id: UUID) -> str:
        stmt = select(func.count()).where(DatasetVersion.dataset_id == dataset_id)
        count = (await self.session.execute(stmt)).scalar() or 0
        return f"v{count + 1}.0.0"

    async def _to_dataset_response(self, dataset: Dataset) -> DatasetResponse:
        count_stmt = select(func.count()).select_from(DatasetVersion).where(
            DatasetVersion.dataset_id == dataset.id
        )
        version_count = (await self.session.execute(count_stmt)).scalar() or 0

        latest_stmt = (
            select(DatasetVersion.version)
            .where(DatasetVersion.dataset_id == dataset.id)
            .order_by(desc(DatasetVersion.created_at))
            .limit(1)
        )
        latest = (await self.session.execute(latest_stmt)).scalar_one_or_none()

        return DatasetResponse(
            id=dataset.id,
            tenant_id=dataset.tenant_id,
            project_id=dataset.project_id,
            name=dataset.name,
            description=dataset.description,
            data_type=dataset.data_type,
            tags=dataset.tags or [],
            created_by=dataset.created_by,
            created_at=dataset.created_at,
            updated_at=dataset.updated_at,
            version_count=version_count,
            latest_version=latest,
        )


def _content_type(file_format: str) -> str:
    mapping = {
        "csv": "text/csv",
        "parquet": "application/octet-stream",
        "json": "application/json",
    }
    return mapping.get(file_format, "application/octet-stream")

"""特征 Pipeline 业务逻辑。"""

import io
import uuid
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from feature_service.pipelines.dag_engine import DagEngine
from feature_service.pipelines.operators import list_operators
from feature_service.schemas.pipeline import (
    FeatureSetResponse,
    OperatorInfo,
    PipelineCreate,
    PipelineExecuteRequest,
    PipelineResponse,
    PipelineUpdate,
)
from platform_common.exceptions import NotFoundError
from platform_common.models.data import DatasetVersion, Project
from platform_common.models.feature import FeaturePipeline, FeatureSet
from platform_common.schemas.pagination import PageParams, PageResult
from platform_common.utils.dataframe_utils import load_dataframe_from_storage
from platform_common.utils.minio_client import upload_bytes


class PipelineService:
    """特征 Pipeline 服务。"""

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
            raise NotFoundError("未找到默认项目")
        return project

    async def create_pipeline(
        self,
        tenant_id: UUID,
        user_id: UUID,
        data: PipelineCreate,
    ) -> PipelineResponse:
        project_id = data.project_id
        if project_id is None:
            project = await self._get_default_project(tenant_id)
            project_id = project.id

        DagEngine(data.dag_definition.model_dump(by_alias=True))

        pipeline = FeaturePipeline(
            tenant_id=tenant_id,
            project_id=project_id,
            name=data.name,
            description=data.description,
            dag_definition=data.dag_definition.model_dump(by_alias=True),
            status="draft",
            created_by=user_id,
        )
        self.session.add(pipeline)
        await self.session.flush()
        return PipelineResponse.model_validate(pipeline)

    async def list_pipelines(
        self,
        tenant_id: UUID,
        params: PageParams,
    ) -> PageResult[PipelineResponse]:
        base = select(FeaturePipeline).where(FeaturePipeline.tenant_id == tenant_id)
        total = (
            await self.session.execute(select(func.count()).select_from(base.subquery()))
        ).scalar() or 0
        stmt = (
            base.order_by(FeaturePipeline.created_at.desc())
            .offset(params.offset)
            .limit(params.page_size)
        )
        result = await self.session.execute(stmt)
        items = [PipelineResponse.model_validate(p) for p in result.scalars().all()]
        return PageResult.create(items, total, params.page, params.page_size)

    async def get_pipeline(self, tenant_id: UUID, pipeline_id: UUID) -> PipelineResponse:
        pipeline = await self._get_pipeline_or_404(tenant_id, pipeline_id)
        return PipelineResponse.model_validate(pipeline)

    async def update_pipeline(
        self,
        tenant_id: UUID,
        pipeline_id: UUID,
        data: PipelineUpdate,
    ) -> PipelineResponse:
        pipeline = await self._get_pipeline_or_404(tenant_id, pipeline_id)
        if data.name is not None:
            pipeline.name = data.name
        if data.description is not None:
            pipeline.description = data.description
        if data.dag_definition is not None:
            DagEngine(data.dag_definition.model_dump(by_alias=True))
            pipeline.dag_definition = data.dag_definition.model_dump(by_alias=True)
        if data.status is not None:
            pipeline.status = data.status
        await self.session.flush()
        return PipelineResponse.model_validate(pipeline)

    async def execute_pipeline(
        self,
        tenant_id: UUID,
        pipeline_id: UUID,
        request: PipelineExecuteRequest,
    ) -> FeatureSetResponse:
        pipeline = await self._get_pipeline_or_404(tenant_id, pipeline_id)

        stmt = select(DatasetVersion).where(DatasetVersion.id == request.dataset_version_id)
        result = await self.session.execute(stmt)
        version = result.scalar_one_or_none()
        if version is None:
            raise NotFoundError("数据集版本不存在")

        df = load_dataframe_from_storage(version.storage_path, version.file_format)
        engine = DagEngine(pipeline.dag_definition)
        transformed = engine.execute(df, target_column=request.target_column)

        parquet_buffer = io.BytesIO()
        transformed.to_parquet(parquet_buffer, index=False)
        parquet_bytes = parquet_buffer.getvalue()

        object_name = f"features/{tenant_id}/{pipeline_id}/{uuid.uuid4()}.parquet"
        storage_path = upload_bytes(object_name, parquet_bytes, "application/octet-stream")

        feature_set = FeatureSet(
            pipeline_id=pipeline_id,
            dataset_version_id=request.dataset_version_id,
            storage_path=storage_path,
            feature_names=transformed.columns.tolist(),
            row_count=len(transformed),
            status="ready",
        )
        self.session.add(feature_set)
        pipeline.status = "active"
        await self.session.flush()
        return FeatureSetResponse.model_validate(feature_set)

    async def list_feature_sets(
        self,
        tenant_id: UUID,
        pipeline_id: UUID | None = None,
    ) -> list[FeatureSetResponse]:
        if pipeline_id:
            await self._get_pipeline_or_404(tenant_id, pipeline_id)
            stmt = select(FeatureSet).where(FeatureSet.pipeline_id == pipeline_id)
        else:
            stmt = (
                select(FeatureSet)
                .join(FeaturePipeline, FeatureSet.pipeline_id == FeaturePipeline.id)
                .where(FeaturePipeline.tenant_id == tenant_id)
            )
        stmt = stmt.order_by(FeatureSet.created_at.desc())
        result = await self.session.execute(stmt)
        return [FeatureSetResponse.model_validate(fs) for fs in result.scalars().all()]

    async def get_feature_set(self, tenant_id: UUID, feature_set_id: UUID) -> FeatureSetResponse:
        stmt = (
            select(FeatureSet)
            .join(FeaturePipeline, FeatureSet.pipeline_id == FeaturePipeline.id)
            .where(FeatureSet.id == feature_set_id, FeaturePipeline.tenant_id == tenant_id)
        )
        result = await self.session.execute(stmt)
        feature_set = result.scalar_one_or_none()
        if feature_set is None:
            raise NotFoundError("特征集不存在")
        return FeatureSetResponse.model_validate(feature_set)

    def get_operators(self) -> list[OperatorInfo]:
        return [OperatorInfo(**op) for op in list_operators()]

    async def _get_pipeline_or_404(self, tenant_id: UUID, pipeline_id: UUID) -> FeaturePipeline:
        stmt = select(FeaturePipeline).where(
            FeaturePipeline.id == pipeline_id,
            FeaturePipeline.tenant_id == tenant_id,
        )
        result = await self.session.execute(stmt)
        pipeline = result.scalar_one_or_none()
        if pipeline is None:
            raise NotFoundError("Pipeline 不存在")
        return pipeline

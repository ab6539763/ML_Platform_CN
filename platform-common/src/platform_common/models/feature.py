"""特征工程 ORM 模型。"""

import uuid
from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from platform_common.database.base import Base
from platform_common.database.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class FeaturePipeline(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """特征 Pipeline 表。"""

    __tablename__ = "feature_pipeline"
    __table_args__ = {"schema": "feature"}

    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    project_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    dag_definition: Mapped[dict] = mapped_column(JSONB, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="draft", nullable=False)
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)


class FeatureSet(Base, UUIDPrimaryKeyMixin):
    """特征集产出表。"""

    __tablename__ = "feature_set"
    __table_args__ = {"schema": "feature"}

    pipeline_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("feature.feature_pipeline.id"),
        nullable=False,
        index=True,
    )
    dataset_version_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    storage_path: Mapped[str] = mapped_column(String(512), nullable=False)
    feature_names: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    row_count: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="ready", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

"""数据集 Pydantic 模型。"""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class DatasetCreate(BaseModel):
    """创建数据集请求。"""

    name: str = Field(min_length=1, max_length=256)
    description: str | None = None
    data_type: str = Field(default="tabular", pattern="^(tabular|image|json|text)$")
    tags: list[str] = Field(default_factory=list)
    project_id: UUID | None = None


class DatasetResponse(BaseModel):
    """数据集响应。"""

    id: UUID
    tenant_id: UUID
    project_id: UUID
    name: str
    description: str | None
    data_type: str
    tags: list[str]
    created_by: UUID | None
    created_at: datetime
    updated_at: datetime
    version_count: int = 0
    latest_version: str | None = None

    model_config = {"from_attributes": True}


class DatasetVersionResponse(BaseModel):
    """数据集版本响应。"""

    id: UUID
    dataset_id: UUID
    version: str
    parent_version_id: UUID | None
    storage_path: str
    file_format: str
    file_size_bytes: int | None
    row_count: int | None
    column_count: int | None
    column_schema: dict | None = Field(None, validation_alias="schema_json")
    checksum: str | None
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class DatasetPreviewResponse(BaseModel):
    """数据预览响应。"""

    columns: list[str]
    rows: list[dict[str, object]]
    total_rows: int
    page: int
    page_size: int


class StatisticsResponse(BaseModel):
    """统计分析响应。"""

    row_count: int
    column_count: int
    missing_summary: dict[str, object]
    numeric_stats: dict[str, object]
    categorical_stats: dict[str, object]


class QualityReportResponse(BaseModel):
    """质量报告响应。"""

    id: UUID
    dataset_version_id: UUID
    report_type: str
    summary: dict[str, object]
    statistics: dict[str, object]
    correlation_matrix: dict[str, object] | None
    issues: list[dict[str, object]]
    created_at: datetime

    model_config = {"from_attributes": True}

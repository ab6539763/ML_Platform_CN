"""特征工程 Pydantic 模型。"""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class PipelineNode(BaseModel):
    """DAG 节点定义。"""

    id: str
    type: str
    params: dict[str, object] = Field(default_factory=dict)


class PipelineEdge(BaseModel):
    """DAG 边定义。"""

    from_node: str = Field(alias="from")
    to_node: str = Field(alias="to")

    model_config = {"populate_by_name": True}


class DagDefinition(BaseModel):
    """Pipeline DAG 定义。"""

    nodes: list[PipelineNode]
    edges: list[PipelineEdge]


class PipelineCreate(BaseModel):
    """创建 Pipeline 请求。"""

    name: str = Field(min_length=1, max_length=256)
    description: str | None = None
    project_id: UUID | None = None
    dag_definition: DagDefinition


class PipelineUpdate(BaseModel):
    """更新 Pipeline 请求。"""

    name: str | None = None
    description: str | None = None
    dag_definition: DagDefinition | None = None
    status: str | None = None


class PipelineResponse(BaseModel):
    """Pipeline 响应。"""

    id: UUID
    tenant_id: UUID
    project_id: UUID
    name: str
    description: str | None
    dag_definition: dict[str, object]
    status: str
    created_by: UUID | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class PipelineExecuteRequest(BaseModel):
    """执行 Pipeline 请求。"""

    dataset_version_id: UUID
    target_column: str | None = None


class FeatureSetResponse(BaseModel):
    """特征集响应。"""

    id: UUID
    pipeline_id: UUID
    dataset_version_id: UUID
    storage_path: str
    feature_names: list[str]
    row_count: int | None
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class OperatorInfo(BaseModel):
    """算子元信息。"""

    type: str
    name: str
    description: str
    params_schema: dict[str, object]

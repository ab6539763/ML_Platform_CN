"""特征工程端到端集成测试。"""

import io
import uuid

import pytest
from httpx import AsyncClient


@pytest.mark.integration
@pytest.mark.asyncio
async def test_pipeline_e2e(data_client: AsyncClient, feature_client: AsyncClient) -> None:
    unique_name = f"feature-e2e-{uuid.uuid4().hex[:8]}"
    resp = await data_client.post(
        "/api/v1/datasets",
        json={"name": unique_name, "data_type": "tabular"},
    )
    assert resp.status_code == 200
    dataset_id = resp.json()["data"]["id"]
    csv_content = (
        b"age,income,city,label\n"
        b"25,5000,beijing,0\n30,8000,shanghai,1\n"
        b"35,6000,beijing,0\n40,12000,shenzhen,1\n"
    )
    resp = await data_client.post(
        f"/api/v1/datasets/{dataset_id}/versions",
        files={"file": ("data.csv", io.BytesIO(csv_content), "text/csv")},
    )
    version_id = resp.json()["data"]["id"]

    # 2. 查看可用算子
    resp = await feature_client.get("/api/v1/features/operators")
    assert resp.status_code == 200
    assert len(resp.json()["data"]) >= 4

    # 3. 创建 Pipeline
    dag = {
        "nodes": [
            {"id": "impute", "type": "SimpleImputer", "params": {"strategy": "mean"}},
            {"id": "scale", "type": "StandardScaler", "params": {}},
        ],
        "edges": [{"from": "impute", "to": "scale"}],
    }
    pipeline_name = f"test-pipeline-{uuid.uuid4().hex[:8]}"
    resp = await feature_client.post(
        "/api/v1/features/pipelines",
        json={"name": pipeline_name, "dag_definition": dag},
    )
    assert resp.status_code == 200
    pipeline_id = resp.json()["data"]["id"]

    # 4. 执行 Pipeline
    resp = await feature_client.post(
        f"/api/v1/features/pipelines/{pipeline_id}/execute",
        json={"dataset_version_id": version_id, "target_column": "label"},
    )
    assert resp.status_code == 200
    feature_set = resp.json()["data"]
    assert feature_set["row_count"] == 4
    assert len(feature_set["feature_names"]) > 0

    # 5. 查询特征集
    resp = await feature_client.get(f"/api/v1/features/feature-sets?pipeline_id={pipeline_id}")
    assert resp.status_code == 200
    assert len(resp.json()["data"]) >= 1

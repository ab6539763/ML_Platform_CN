"""数据集 API 集成测试。"""

import io
import uuid

import pytest
from httpx import AsyncClient


@pytest.mark.integration
@pytest.mark.asyncio
async def test_create_and_upload_dataset(data_client: AsyncClient) -> None:
    unique_name = f"iris-test-{uuid.uuid4().hex[:8]}"
    resp = await data_client.post(
        "/api/v1/datasets",
        json={"name": unique_name, "description": "测试数据集", "data_type": "tabular"},
    )
    assert resp.status_code == 200
    dataset_id = resp.json()["data"]["id"]

    csv_content = b"sepal_length,sepal_width,species\n5.1,3.5,setosa\n4.9,3.0,setosa\n4.7,3.2,setosa\n"
    resp = await data_client.post(
        f"/api/v1/datasets/{dataset_id}/versions",
        files={"file": ("iris.csv", io.BytesIO(csv_content), "text/csv")},
    )
    assert resp.status_code == 200
    version = resp.json()["data"]
    assert version["row_count"] == 3
    version_id = version["id"]

    resp = await data_client.get(f"/api/v1/datasets/{dataset_id}/versions/{version_id}/preview")
    assert resp.status_code == 200
    preview = resp.json()["data"]
    assert len(preview["rows"]) == 3

    resp = await data_client.get(f"/api/v1/datasets/{dataset_id}/versions/{version_id}/statistics")
    assert resp.status_code == 200
    assert resp.json()["data"]["row_count"] == 3

    resp = await data_client.get(
        f"/api/v1/datasets/{dataset_id}/versions/{version_id}/quality-report"
    )
    assert resp.status_code == 200
    assert "summary" in resp.json()["data"]

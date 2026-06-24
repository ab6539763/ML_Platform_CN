"""DAG 引擎单元测试。"""

import pandas as pd
import pytest

from feature_service.pipelines.dag_engine import DagEngine
from platform_common.exceptions import ValidationError


@pytest.fixture
def sample_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "a": [1.0, 2.0, None, 4.0],
            "b": [10.0, 20.0, 30.0, 40.0],
            "label": ["x", "y", "x", "y"],
        }
    )


def test_topological_sort() -> None:
    dag = {
        "nodes": [
            {"id": "impute", "type": "SimpleImputer", "params": {"strategy": "mean"}},
            {"id": "scale", "type": "StandardScaler", "params": {}},
        ],
        "edges": [{"from": "impute", "to": "scale"}],
    }
    engine = DagEngine(dag)
    order = engine.topological_sort()
    assert order.index("impute") < order.index("scale")


def test_cycle_detection() -> None:
    dag = {
        "nodes": [
            {"id": "a", "type": "StandardScaler", "params": {}},
            {"id": "b", "type": "MinMaxScaler", "params": {}},
        ],
        "edges": [
            {"from": "a", "to": "b"},
            {"from": "b", "to": "a"},
        ],
    }
    engine = DagEngine(dag)
    with pytest.raises(ValidationError):
        engine.topological_sort()


def test_execute_pipeline(sample_df: pd.DataFrame) -> None:
    dag = {
        "nodes": [
            {"id": "impute", "type": "SimpleImputer", "params": {"strategy": "mean"}},
            {"id": "scale", "type": "StandardScaler", "params": {}},
        ],
        "edges": [{"from": "impute", "to": "scale"}],
    }
    engine = DagEngine(dag)
    result = engine.execute(sample_df)
    assert result.shape[0] == 4
    assert result["a"].isnull().sum() == 0

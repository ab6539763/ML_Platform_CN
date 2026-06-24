"""内置特征工程算子。"""

from typing import Any

import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.feature_selection import SelectKBest, f_classif
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import LabelEncoder, MinMaxScaler, StandardScaler

OPERATOR_REGISTRY: dict[str, dict[str, Any]] = {
    "SimpleImputer": {
        "name": "缺失值填充",
        "description": "使用均值/中位数/众数填充缺失值",
        "params_schema": {
            "strategy": {
                "type": "string",
                "default": "mean",
                "enum": ["mean", "median", "most_frequent"],
            }
        },
    },
    "StandardScaler": {
        "name": "标准化",
        "description": "零均值单位方差标准化",
        "params_schema": {},
    },
    "MinMaxScaler": {
        "name": "归一化",
        "description": "Min-Max 缩放到 [0,1]",
        "params_schema": {},
    },
    "LabelEncoder": {
        "name": "标签编码",
        "description": "将类别变量编码为数值",
        "params_schema": {"columns": {"type": "array", "items": {"type": "string"}}},
    },
    "SelectKBest": {
        "name": "特征选择",
        "description": "选择 K 个最佳特征",
        "params_schema": {"k": {"type": "integer", "default": 10}},
    },
    "PCA": {
        "name": "主成分分析",
        "description": "PCA 降维",
        "params_schema": {"n_components": {"type": "integer", "default": 5}},
    },
}


def list_operators() -> list[dict[str, Any]]:
    """列出所有可用算子。"""
    return [{"type": k, **v} for k, v in OPERATOR_REGISTRY.items()]


def apply_operator(
    df: pd.DataFrame,
    op_type: str,
    params: dict[str, Any],
    target_column: str | None = None,
) -> pd.DataFrame:
    """对 DataFrame 应用单个算子。"""
    result = df.copy()
    numeric_cols = result.select_dtypes(include=[np.number]).columns.tolist()

    if op_type == "SimpleImputer":
        strategy = params.get("strategy", "mean")
        imputer = SimpleImputer(strategy=strategy)
        if numeric_cols:
            result[numeric_cols] = imputer.fit_transform(result[numeric_cols])
        return result

    if op_type == "StandardScaler":
        if numeric_cols:
            scaler = StandardScaler()
            result[numeric_cols] = scaler.fit_transform(result[numeric_cols])
        return result

    if op_type == "MinMaxScaler":
        if numeric_cols:
            scaler = MinMaxScaler()
            result[numeric_cols] = scaler.fit_transform(result[numeric_cols])
        return result

    if op_type == "LabelEncoder":
        columns = params.get("columns", [])
        for col in columns:
            if col in result.columns:
                le = LabelEncoder()
                result[col] = le.fit_transform(result[col].astype(str))
        return result

    if op_type == "SelectKBest":
        if target_column is None or target_column not in result.columns:
            return result
        k = int(params.get("k", 10))
        feature_cols = [c for c in numeric_cols if c != target_column]
        if not feature_cols:
            return result
        k = min(k, len(feature_cols))
        X = result[feature_cols].fillna(0)
        y = result[target_column]
        if y.dtype == object or str(y.dtype) == "category":
            y = LabelEncoder().fit_transform(y.astype(str))
        selector = SelectKBest(f_classif, k=k)
        selector.fit(X, y)
        mask = selector.get_support()
        selected = [c for c, m in zip(feature_cols, mask, strict=True) if m]
        keep_cols = selected + ([target_column] if target_column in result.columns else [])
        return result[keep_cols]

    if op_type == "PCA":
        n_components = int(params.get("n_components", 5))
        if len(numeric_cols) < 2:
            return result
        n_components = min(n_components, len(numeric_cols))
        pca = PCA(n_components=n_components)
        transformed = pca.fit_transform(result[numeric_cols].fillna(0))
        pca_cols = [f"pca_{i}" for i in range(n_components)]
        pca_df = pd.DataFrame(transformed, columns=pca_cols, index=result.index)
        non_numeric = result.drop(columns=numeric_cols)
        return pd.concat([pca_df, non_numeric], axis=1)

    msg = f"未知算子类型: {op_type}"
    raise ValueError(msg)

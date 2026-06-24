"""数据分析与质量检测。"""

import json
from typing import Any

import numpy as np
import pandas as pd

from platform_common.utils.dataframe_utils import (
    compute_checksum,
    detect_file_format,
    extract_schema,
    load_dataframe_from_bytes,
    load_dataframe_from_storage,
)

__all__ = [
    "compute_checksum",
    "detect_file_format",
    "extract_schema",
    "load_dataframe_from_bytes",
    "load_dataframe_from_storage",
]


def compute_statistics(df: pd.DataFrame) -> dict[str, Any]:
    """计算数据集统计信息。"""
    missing = df.isnull().sum()
    missing_pct = (missing / len(df) * 100).round(2) if len(df) > 0 else missing

    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    categorical_cols = df.select_dtypes(exclude=[np.number]).columns.tolist()

    numeric_stats: dict[str, Any] = {}
    for col in numeric_cols:
        series = df[col].dropna()
        if len(series) == 0:
            continue
        numeric_stats[col] = {
            "mean": round(float(series.mean()), 4),
            "std": round(float(series.std()), 4),
            "min": round(float(series.min()), 4),
            "max": round(float(series.max()), 4),
            "median": round(float(series.median()), 4),
        }

    categorical_stats: dict[str, Any] = {}
    for col in categorical_cols:
        value_counts = df[col].value_counts().head(10)
        categorical_stats[col] = {
            "unique_count": int(df[col].nunique()),
            "top_values": {str(k): int(v) for k, v in value_counts.items()},
        }

    return {
        "row_count": len(df),
        "column_count": len(df.columns),
        "missing_summary": {
            "counts": {k: int(v) for k, v in missing.items()},
            "percentages": {k: float(v) for k, v in missing_pct.items()},
        },
        "numeric_stats": numeric_stats,
        "categorical_stats": categorical_stats,
    }


def compute_correlation(df: pd.DataFrame) -> dict[str, Any] | None:
    """计算数值列相关性矩阵。"""
    numeric_df = df.select_dtypes(include=[np.number])
    if numeric_df.shape[1] < 2:
        return None
    corr = numeric_df.corr().round(4)
    return {"columns": corr.columns.tolist(), "matrix": corr.values.tolist()}


def detect_quality_issues(df: pd.DataFrame) -> list[dict[str, Any]]:
    """检测数据质量问题。"""
    issues: list[dict[str, Any]] = []
    row_count = len(df)

    for col in df.columns:
        missing_count = int(df[col].isnull().sum())
        if row_count > 0 and missing_count / row_count > 0.5:
            issues.append(
                {
                    "severity": "warning",
                    "column": col,
                    "type": "high_missing_rate",
                    "message": f"列 {col} 缺失率超过 50%（{missing_count}/{row_count}）",
                }
            )

        if df[col].dtype in [np.float64, np.int64, float, int]:
            series = df[col].dropna()
            if len(series) > 0:
                q1, q3 = series.quantile(0.25), series.quantile(0.75)
                iqr = q3 - q1
                if iqr > 0:
                    outliers = ((series < q1 - 1.5 * iqr) | (series > q3 + 1.5 * iqr)).sum()
                    if outliers / len(series) > 0.05:
                        issues.append(
                            {
                                "severity": "info",
                                "column": col,
                                "type": "outliers",
                                "message": f"列 {col} 存在较多异常值（{int(outliers)} 个）",
                            }
                        )

    dup_count = int(df.duplicated().sum())
    if row_count > 0 and dup_count / row_count > 0.1:
        issues.append(
            {
                "severity": "warning",
                "type": "duplicates",
                "message": f"重复行占比 {dup_count}/{row_count}",
            }
        )

    return issues


def generate_quality_report(df: pd.DataFrame) -> dict[str, Any]:
    """生成完整质量报告。"""
    stats = compute_statistics(df)
    correlation = compute_correlation(df)
    issues = detect_quality_issues(df)

    missing_pcts = stats["missing_summary"]["percentages"]
    avg_missing = float(np.mean(list(missing_pcts.values()))) if missing_pcts else 0.0

    summary = {
        "row_count": stats["row_count"],
        "column_count": stats["column_count"],
        "avg_missing_rate": round(avg_missing, 2),
        "issue_count": len(issues),
        "duplicate_rate": round(
            float(df.duplicated().sum() / len(df) * 100) if len(df) > 0 else 0.0,
            2,
        ),
    }

    return {
        "summary": summary,
        "statistics": stats,
        "correlation_matrix": correlation,
        "issues": issues,
    }


def preview_dataframe(
    df: pd.DataFrame,
    page: int = 1,
    page_size: int = 20,
) -> dict[str, Any]:
    """分页预览 DataFrame。"""
    start = (page - 1) * page_size
    end = start + page_size
    slice_df = df.iloc[start:end]
    rows = json.loads(slice_df.to_json(orient="records", date_format="iso"))
    return {
        "columns": df.columns.tolist(),
        "rows": rows,
        "total_rows": len(df),
        "page": page,
        "page_size": page_size,
    }

"""数据分析单元测试。"""

import pandas as pd
import pytest

from data_service.services.analysis_service import (
    compute_correlation,
    compute_statistics,
    detect_quality_issues,
    generate_quality_report,
    preview_dataframe,
)


@pytest.fixture
def sample_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "age": [25, 30, None, 40, 35],
            "income": [5000, 8000, 6000, 12000, 9000],
            "city": ["北京", "上海", "北京", "深圳", "上海"],
        }
    )


def test_compute_statistics(sample_df: pd.DataFrame) -> None:
    stats = compute_statistics(sample_df)
    assert stats["row_count"] == 5
    assert stats["column_count"] == 3
    assert "age" in stats["missing_summary"]["counts"]
    assert "income" in stats["numeric_stats"]


def test_compute_correlation(sample_df: pd.DataFrame) -> None:
    corr = compute_correlation(sample_df)
    assert corr is not None
    assert "columns" in corr


def test_detect_quality_issues(sample_df: pd.DataFrame) -> None:
    issues = detect_quality_issues(sample_df)
    assert isinstance(issues, list)


def test_generate_quality_report(sample_df: pd.DataFrame) -> None:
    report = generate_quality_report(sample_df)
    assert "summary" in report
    assert "issues" in report
    assert report["summary"]["row_count"] == 5


def test_preview_dataframe(sample_df: pd.DataFrame) -> None:
    preview = preview_dataframe(sample_df, page=1, page_size=2)
    assert len(preview["rows"]) == 2
    assert preview["total_rows"] == 5

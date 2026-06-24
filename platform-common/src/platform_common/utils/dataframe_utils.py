"""DataFrame 加载与解析工具。"""

import hashlib
from io import BytesIO

import pandas as pd

from platform_common.utils.minio_client import download_bytes


def compute_checksum(data: bytes) -> str:
    """计算 SHA256 校验和。"""
    return hashlib.sha256(data).hexdigest()


def detect_file_format(filename: str) -> str:
    """根据文件名检测格式。"""
    lower = filename.lower()
    if lower.endswith(".csv"):
        return "csv"
    if lower.endswith(".parquet"):
        return "parquet"
    if lower.endswith(".json") or lower.endswith(".jsonl"):
        return "json"
    if lower.endswith(".zip"):
        return "folder"
    return "csv"


def load_dataframe_from_bytes(data: bytes, file_format: str) -> pd.DataFrame:
    """从字节加载 DataFrame。"""
    buffer = BytesIO(data)
    if file_format == "csv":
        return pd.read_csv(buffer)
    if file_format == "parquet":
        return pd.read_parquet(buffer)
    if file_format == "json":
        try:
            return pd.read_json(buffer)
        except ValueError:
            buffer.seek(0)
            return pd.read_json(buffer, lines=True)
    msg = f"不支持的文件格式: {file_format}"
    raise ValueError(msg)


def load_dataframe_from_storage(storage_path: str, file_format: str) -> pd.DataFrame:
    """从 MinIO 存储路径加载 DataFrame。"""
    object_name = storage_path.split("/", 1)[1]
    data = download_bytes(object_name)
    return load_dataframe_from_bytes(data, file_format)


def extract_schema(df: pd.DataFrame) -> dict[str, str]:
    """提取列 schema。"""
    return {col: str(dtype) for col, dtype in df.dtypes.items()}

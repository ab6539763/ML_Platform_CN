"""MinIO 对象存储客户端封装。"""

import contextlib
import io
from typing import BinaryIO

from minio import Minio
from minio.error import S3Error

from platform_common.config.settings import Settings, get_settings

_minio_client: Minio | None = None


def get_minio_client(settings: Settings | None = None) -> Minio:
    """获取 MinIO 客户端单例。"""
    global _minio_client
    if _minio_client is None:
        settings = settings or get_settings()
        _minio_client = Minio(
            settings.minio_endpoint,
            access_key=settings.minio_access_key,
            secret_key=settings.minio_secret_key,
            secure=settings.minio_secure,
        )
    return _minio_client


def reset_minio() -> None:
    """重置 MinIO 客户端（测试用）。"""
    global _minio_client
    _minio_client = None


def ensure_bucket(settings: Settings | None = None) -> None:
    """确保存储桶存在。"""
    settings = settings or get_settings()
    client = get_minio_client(settings)
    if not client.bucket_exists(settings.minio_bucket):
        client.make_bucket(settings.minio_bucket)


def upload_bytes(
    object_name: str,
    data: bytes,
    content_type: str = "application/octet-stream",
    settings: Settings | None = None,
) -> str:
    """上传字节数据到 MinIO，返回对象路径。"""
    settings = settings or get_settings()
    ensure_bucket(settings)
    client = get_minio_client(settings)
    client.put_object(
        settings.minio_bucket,
        object_name,
        io.BytesIO(data),
        length=len(data),
        content_type=content_type,
    )
    return f"{settings.minio_bucket}/{object_name}"


def upload_fileobj(
    object_name: str,
    file_obj: BinaryIO,
    length: int,
    content_type: str = "application/octet-stream",
    settings: Settings | None = None,
) -> str:
    """上传文件流到 MinIO。"""
    settings = settings or get_settings()
    ensure_bucket(settings)
    client = get_minio_client(settings)
    client.put_object(
        settings.minio_bucket,
        object_name,
        file_obj,
        length=length,
        content_type=content_type,
    )
    return f"{settings.minio_bucket}/{object_name}"


def download_bytes(object_name: str, settings: Settings | None = None) -> bytes:
    """从 MinIO 下载对象为字节。"""
    settings = settings or get_settings()
    client = get_minio_client(settings)
    response = client.get_object(settings.minio_bucket, object_name)
    try:
        return response.read()
    finally:
        response.close()
        response.release_conn()


def delete_object(object_name: str, settings: Settings | None = None) -> None:
    """删除 MinIO 对象。"""
    settings = settings or get_settings()
    client = get_minio_client(settings)
    with contextlib.suppress(S3Error):
        client.remove_object(settings.minio_bucket, object_name)


def check_minio_health(settings: Settings | None = None) -> bool:
    """检查 MinIO 连通性。"""
    try:
        settings = settings or get_settings()
        client = get_minio_client(settings)
        client.bucket_exists(settings.minio_bucket)
        return True
    except Exception:
        return False

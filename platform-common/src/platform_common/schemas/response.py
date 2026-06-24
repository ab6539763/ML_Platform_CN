"""统一 API 返回体。"""

from datetime import UTC, datetime
from typing import Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    """统一成功响应结构。"""

    code: int = Field(default=0, description="业务状态码，0 表示成功")
    message: str = Field(default="success", description="响应消息")
    data: T | None = Field(default=None, description="响应数据")
    trace_id: str = Field(description="链路追踪 ID")
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="响应时间戳（UTC）",
    )

    @classmethod
    def success(
        cls,
        data: T | None = None,
        message: str = "success",
        trace_id: str = "",
    ) -> "ApiResponse[T]":
        """构建成功响应。"""
        return cls(code=0, message=message, data=data, trace_id=trace_id)

    @classmethod
    def fail(
        cls,
        code: int,
        message: str,
        trace_id: str = "",
        data: T | None = None,
    ) -> "ApiResponse[T]":
        """构建失败响应。"""
        return cls(code=code, message=message, data=data, trace_id=trace_id)


class ErrorResponse(BaseModel):
    """错误响应详情（用于 OpenAPI 文档）。"""

    code: int
    message: str
    trace_id: str
    timestamp: datetime
    details: dict[str, object] | None = None

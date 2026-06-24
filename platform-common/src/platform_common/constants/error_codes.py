"""统一业务错误码定义。"""

from enum import IntEnum


class ErrorCode(IntEnum):
    """API 业务错误码。"""

    SUCCESS = 0
    VALIDATION_ERROR = 40001
    UNAUTHORIZED = 40100
    FORBIDDEN = 40300
    NOT_FOUND = 40400
    CONFLICT = 40900
    RATE_LIMITED = 42900
    INTERNAL_ERROR = 50000
    DATABASE_ERROR = 50001
    REDIS_ERROR = 50002

    @property
    def message(self) -> str:
        """默认错误消息。"""
        messages: dict[int, str] = {
            self.SUCCESS: "success",
            self.VALIDATION_ERROR: "参数校验失败",
            self.UNAUTHORIZED: "未认证，请先登录",
            self.FORBIDDEN: "无权限访问该资源",
            self.NOT_FOUND: "资源不存在",
            self.CONFLICT: "资源冲突",
            self.RATE_LIMITED: "请求过于频繁，请稍后再试",
            self.INTERNAL_ERROR: "服务器内部错误",
            self.DATABASE_ERROR: "数据库操作失败",
            self.REDIS_ERROR: "缓存服务异常",
        }
        return messages.get(self.value, "未知错误")

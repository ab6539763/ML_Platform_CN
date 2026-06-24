"""业务异常基类与常用异常。"""

from platform_common.constants.error_codes import ErrorCode


class BizException(Exception):
    """业务异常基类，携带错误码与 HTTP 状态码。"""

    def __init__(
        self,
        code: ErrorCode | int = ErrorCode.INTERNAL_ERROR,
        message: str | None = None,
        http_status: int = 400,
        details: dict[str, object] | None = None,
    ) -> None:
        if isinstance(code, ErrorCode):
            self.code = code.value
            self.message = message or code.message
        else:
            self.code = code
            self.message = message or "业务处理失败"
        self.http_status = http_status
        self.details = details or {}
        super().__init__(self.message)


class ValidationError(BizException):
    """参数校验异常。"""

    def __init__(
        self,
        message: str = ErrorCode.VALIDATION_ERROR.message,
        details: dict[str, object] | None = None,
    ) -> None:
        super().__init__(
            code=ErrorCode.VALIDATION_ERROR,
            message=message,
            http_status=422,
            details=details,
        )


class AuthenticationError(BizException):
    """认证失败异常。"""

    def __init__(self, message: str = ErrorCode.UNAUTHORIZED.message) -> None:
        super().__init__(
            code=ErrorCode.UNAUTHORIZED,
            message=message,
            http_status=401,
        )


class AuthorizationError(BizException):
    """授权失败异常。"""

    def __init__(self, message: str = ErrorCode.FORBIDDEN.message) -> None:
        super().__init__(
            code=ErrorCode.FORBIDDEN,
            message=message,
            http_status=403,
        )


class NotFoundError(BizException):
    """资源不存在异常。"""

    def __init__(self, message: str = ErrorCode.NOT_FOUND.message) -> None:
        super().__init__(
            code=ErrorCode.NOT_FOUND,
            message=message,
            http_status=404,
        )


class ConflictError(BizException):
    """资源冲突异常。"""

    def __init__(self, message: str = ErrorCode.CONFLICT.message) -> None:
        super().__init__(
            code=ErrorCode.CONFLICT,
            message=message,
            http_status=409,
        )


class RateLimitError(BizException):
    """限流异常。"""

    def __init__(self, message: str = ErrorCode.RATE_LIMITED.message) -> None:
        super().__init__(
            code=ErrorCode.RATE_LIMITED,
            message=message,
            http_status=429,
        )

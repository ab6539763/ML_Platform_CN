"""统一异常体系。"""

from platform_common.exceptions.base import (
    AuthenticationError,
    AuthorizationError,
    BizException,
    ConflictError,
    NotFoundError,
    RateLimitError,
    ValidationError,
)

__all__ = [
    "AuthenticationError",
    "AuthorizationError",
    "BizException",
    "ConflictError",
    "NotFoundError",
    "RateLimitError",
    "ValidationError",
]

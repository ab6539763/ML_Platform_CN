"""异常体系测试。"""

import pytest

from platform_common.constants.error_codes import ErrorCode
from platform_common.exceptions import (
    AuthenticationError,
    AuthorizationError,
    BizException,
    NotFoundError,
    ValidationError,
)


def test_biz_exception_defaults() -> None:
    exc = BizException()
    assert exc.code == ErrorCode.INTERNAL_ERROR.value
    assert exc.http_status == 400


def test_validation_error() -> None:
    exc = ValidationError(details={"field": "name"})
    assert exc.code == ErrorCode.VALIDATION_ERROR.value
    assert exc.http_status == 422
    assert exc.details == {"field": "name"}


def test_authentication_error() -> None:
    exc = AuthenticationError()
    assert exc.code == ErrorCode.UNAUTHORIZED.value
    assert exc.http_status == 401


def test_authorization_error() -> None:
    exc = AuthorizationError("无权限")
    assert exc.message == "无权限"
    assert exc.http_status == 403


def test_not_found_error() -> None:
    exc = NotFoundError()
    assert exc.http_status == 404

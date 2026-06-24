"""RBAC 权限检查测试。"""

import pytest

from platform_common.exceptions import AuthorizationError
from platform_common.security.rbac import RBACChecker


def test_has_exact_permission() -> None:
    assert RBACChecker.has_permission(["dataset:read"], "dataset:read") is True


def test_has_wildcard_permission() -> None:
    assert RBACChecker.has_permission(["*"], "anything:write") is True
    assert RBACChecker.has_permission(["dataset:*"], "dataset:read") is True


def test_missing_permission() -> None:
    assert RBACChecker.has_permission(["dataset:read"], "dataset:write") is False


def test_check_permissions_all_required() -> None:
    RBACChecker.check_permissions(
        ["dataset:read", "dataset:write"],
        ["dataset:read"],
        require_all=True,
    )


def test_check_permissions_missing_raises() -> None:
    with pytest.raises(AuthorizationError):
        RBACChecker.check_permissions(
            ["dataset:read"],
            ["dataset:write"],
            require_all=True,
        )


def test_check_permissions_any() -> None:
    RBACChecker.check_permissions(
        ["dataset:read"],
        ["dataset:write", "dataset:read"],
        require_all=False,
    )

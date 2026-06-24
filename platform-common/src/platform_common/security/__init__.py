"""安全与鉴权模块。"""

from platform_common.security.dependencies import (
    CurrentUser,
    get_current_user,
    require_permissions,
)
from platform_common.security.jwt import (
    TokenPayload,
    create_access_token,
    create_refresh_token,
    decode_token,
)
from platform_common.security.password import hash_password, verify_password
from platform_common.security.rbac import RBACChecker

__all__ = [
    "CurrentUser",
    "RBACChecker",
    "TokenPayload",
    "create_access_token",
    "create_refresh_token",
    "decode_token",
    "get_current_user",
    "hash_password",
    "require_permissions",
    "verify_password",
]

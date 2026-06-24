"""FastAPI 安全依赖注入。"""

from collections.abc import Callable
from dataclasses import dataclass, field
from uuid import UUID

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from platform_common.exceptions import AuthenticationError, AuthorizationError
from platform_common.security.jwt import TokenPayload, decode_token
from platform_common.security.rbac import RBACChecker

_bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class CurrentUser:
    """当前登录用户上下文。"""

    id: UUID
    tenant_id: UUID
    username: str
    permissions: list[str] = field(default_factory=list)


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> CurrentUser:
    """从 JWT 中解析当前用户。"""
    if credentials is None or not credentials.credentials:
        raise AuthenticationError()

    payload: TokenPayload = decode_token(credentials.credentials)
    if payload.token_type != "access":
        raise AuthenticationError("无效的 Access Token")

    user = CurrentUser(
        id=UUID(payload.sub),
        tenant_id=UUID(payload.tenant_id),
        username=payload.username,
        permissions=payload.permissions,
    )
    request.state.user_id = str(user.id)
    request.state.tenant_id = str(user.tenant_id)
    return user


def require_permissions(
    *permissions: str,
    require_all: bool = True,
) -> Callable[..., CurrentUser]:
    """权限校验装饰器依赖。"""

    async def _checker(
        current_user: CurrentUser = Depends(get_current_user),
    ) -> CurrentUser:
        try:
            RBACChecker.check_permissions(
                current_user.permissions,
                list(permissions),
                require_all=require_all,
            )
        except AuthorizationError:
            raise
        except Exception as exc:
            raise AuthorizationError() from exc
        return current_user

    return _checker

"""JWT Token 生成与解析。"""

from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from jose import JWTError, jwt
from pydantic import BaseModel, Field

from platform_common.config.settings import Settings, get_settings
from platform_common.exceptions import AuthenticationError


class TokenPayload(BaseModel):
    """JWT 载荷。"""

    sub: str = Field(description="用户 ID")
    tenant_id: str = Field(description="租户 ID")
    username: str = Field(description="用户名")
    permissions: list[str] = Field(default_factory=list, description="权限码列表")
    token_type: str = Field(default="access", description="Token 类型：access / refresh")
    exp: datetime | None = None


def _build_expires(delta: timedelta) -> datetime:
    return datetime.now(UTC) + delta


def create_access_token(
    user_id: UUID,
    tenant_id: UUID,
    username: str,
    permissions: list[str],
    settings: Settings | None = None,
) -> str:
    """创建访问令牌。"""
    settings = settings or get_settings()
    expire = _build_expires(timedelta(minutes=settings.jwt_access_token_expire_minutes))
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "tenant_id": str(tenant_id),
        "username": username,
        "permissions": permissions,
        "token_type": "access",
        "exp": expire,
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def create_refresh_token(
    user_id: UUID,
    tenant_id: UUID,
    username: str,
    settings: Settings | None = None,
) -> str:
    """创建刷新令牌。"""
    settings = settings or get_settings()
    expire = _build_expires(timedelta(days=settings.jwt_refresh_token_expire_days))
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "tenant_id": str(tenant_id),
        "username": username,
        "permissions": [],
        "token_type": "refresh",
        "exp": expire,
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_token(token: str, settings: Settings | None = None) -> TokenPayload:
    """解析并校验 JWT Token。"""
    settings = settings or get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
        return TokenPayload(**payload)
    except JWTError as exc:
        raise AuthenticationError("Token 无效或已过期") from exc

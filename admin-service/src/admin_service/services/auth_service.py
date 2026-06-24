"""认证业务逻辑。"""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from admin_service.schemas.auth import TokenResponse, UserInfoResponse
from platform_common.config.settings import Settings
from platform_common.constants.enums import AuditAction, UserStatus
from platform_common.exceptions import AuthenticationError, NotFoundError
from platform_common.middleware.trace import get_trace_id
from platform_common.models.audit import AuditLog
from platform_common.models.auth import Role, User
from platform_common.security.jwt import (
    TokenPayload,
    create_access_token,
    create_refresh_token,
    decode_token,
)
from platform_common.security.password import verify_password


class AuthService:
    """认证服务。"""

    def __init__(self, session: AsyncSession, settings: Settings) -> None:
        self.session = session
        self.settings = settings

    async def _get_user_by_username(self, username: str) -> User | None:
        stmt = (
            select(User)
            .options(selectinload(User.roles).selectinload(Role.permissions))
            .where(User.username == username, User.deleted_at.is_(None))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def _collect_permissions(self, user: User) -> list[str]:
        permissions: set[str] = set()
        for role in user.roles:
            for perm in role.permissions:
                permissions.add(perm.code)
        return sorted(permissions)

    async def login(
        self,
        username: str,
        password: str,
        ip_address: str | None = None,
    ) -> TokenResponse:
        """用户登录，返回 JWT Token 对。"""
        user = await self._get_user_by_username(username)
        if user is None or not verify_password(password, user.password_hash):
            raise AuthenticationError("用户名或密码错误")

        if user.status != UserStatus.ACTIVE.value:
            raise AuthenticationError("用户已被锁定或禁用")

        permissions = await self._collect_permissions(user)
        access_token = create_access_token(
            user_id=user.id,
            tenant_id=user.tenant_id,
            username=user.username,
            permissions=permissions,
            settings=self.settings,
        )
        refresh_token = create_refresh_token(
            user_id=user.id,
            tenant_id=user.tenant_id,
            username=user.username,
            settings=self.settings,
        )

        user.last_login_at = datetime.now(UTC)
        await self._write_audit_log(
            tenant_id=user.tenant_id,
            user_id=user.id,
            action=AuditAction.LOGIN.value,
            ip_address=ip_address,
        )
        await self.session.flush()

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=self.settings.jwt_access_token_expire_minutes * 60,
        )

    async def refresh_token(self, refresh_token: str) -> TokenResponse:
        """使用 Refresh Token 换取新的 Access Token。"""
        payload: TokenPayload = decode_token(refresh_token, self.settings)
        if payload.token_type != "refresh":
            raise AuthenticationError("无效的 Refresh Token")

        user = await self._get_user_by_id(UUID(payload.sub))
        if user is None or user.status != UserStatus.ACTIVE.value:
            raise AuthenticationError("用户不存在或已禁用")

        permissions = await self._collect_permissions(user)
        new_access = create_access_token(
            user_id=user.id,
            tenant_id=user.tenant_id,
            username=user.username,
            permissions=permissions,
            settings=self.settings,
        )
        new_refresh = create_refresh_token(
            user_id=user.id,
            tenant_id=user.tenant_id,
            username=user.username,
            settings=self.settings,
        )
        return TokenResponse(
            access_token=new_access,
            refresh_token=new_refresh,
            expires_in=self.settings.jwt_access_token_expire_minutes * 60,
        )

    async def get_user_info(self, user_id: UUID) -> UserInfoResponse:
        """获取用户详情。"""
        user = await self._get_user_by_id(user_id)
        if user is None:
            raise NotFoundError("用户不存在")

        permissions = await self._collect_permissions(user)
        return UserInfoResponse(
            id=str(user.id),
            tenant_id=str(user.tenant_id),
            username=user.username,
            email=user.email,
            display_name=user.display_name,
            permissions=permissions,
        )

    async def _get_user_by_id(self, user_id: UUID) -> User | None:
        stmt = (
            select(User)
            .options(selectinload(User.roles).selectinload(Role.permissions))
            .where(User.id == user_id, User.deleted_at.is_(None))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def _write_audit_log(
        self,
        tenant_id: UUID,
        user_id: UUID,
        action: str,
        ip_address: str | None,
    ) -> None:
        log = AuditLog(
            tenant_id=tenant_id,
            user_id=user_id,
            action=action,
            resource_type="auth",
            detail={"username": "login"},
            ip_address=ip_address,
            trace_id=get_trace_id(),
        )
        self.session.add(log)

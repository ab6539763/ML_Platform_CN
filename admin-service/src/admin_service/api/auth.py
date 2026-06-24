"""认证 API 路由。"""

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from admin_service.schemas.auth import LoginRequest, RefreshRequest, TokenResponse, UserInfoResponse
from admin_service.services.auth_service import AuthService
from platform_common.config.settings import Settings, get_settings
from platform_common.database.session import get_async_session
from platform_common.middleware.trace import get_trace_id
from platform_common.schemas.response import ApiResponse
from platform_common.security.dependencies import CurrentUser, get_current_user

router = APIRouter(prefix="/auth", tags=["认证"])


def _get_auth_service(
    session: AsyncSession = Depends(get_async_session),
    settings: Settings = Depends(get_settings),
) -> AuthService:
    return AuthService(session=session, settings=settings)


@router.post("/login", summary="用户登录")
async def login(
    body: LoginRequest,
    request: Request,
    service: AuthService = Depends(_get_auth_service),
) -> ApiResponse[TokenResponse]:
    """用户名密码登录，返回 JWT Token。"""
    client_ip = request.client.host if request.client else None
    tokens = await service.login(body.username, body.password, ip_address=client_ip)
    return ApiResponse.success(data=tokens, trace_id=get_trace_id())


@router.post("/refresh", summary="刷新 Token")
async def refresh_token(
    body: RefreshRequest,
    service: AuthService = Depends(_get_auth_service),
) -> ApiResponse[TokenResponse]:
    """使用 Refresh Token 获取新的 Token 对。"""
    tokens = await service.refresh_token(body.refresh_token)
    return ApiResponse.success(data=tokens, trace_id=get_trace_id())


@router.get("/me", summary="获取当前用户信息")
async def get_me(
    current_user: CurrentUser = Depends(get_current_user),
    service: AuthService = Depends(_get_auth_service),
) -> ApiResponse[UserInfoResponse]:
    """获取当前登录用户信息。"""
    user_info = await service.get_user_info(current_user.id)
    return ApiResponse.success(data=user_info, trace_id=get_trace_id())

"""认证相关请求/响应模型。"""

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    """登录请求。"""

    username: str = Field(min_length=1, max_length=64, description="用户名")
    password: str = Field(min_length=1, max_length=128, description="密码")


class TokenResponse(BaseModel):
    """Token 响应。"""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int = Field(description="Access Token 过期秒数")


class RefreshRequest(BaseModel):
    """刷新 Token 请求。"""

    refresh_token: str


class UserInfoResponse(BaseModel):
    """当前用户信息。"""

    id: str
    tenant_id: str
    username: str
    email: str
    display_name: str | None
    permissions: list[str]

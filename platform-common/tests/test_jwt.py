"""JWT Token 测试。"""

from uuid import uuid4

import pytest

from platform_common.config.settings import Settings
from platform_common.exceptions import AuthenticationError
from platform_common.security.jwt import (
    create_access_token,
    create_refresh_token,
    decode_token,
)


@pytest.fixture
def test_settings() -> Settings:
    return Settings(
        jwt_secret_key="test-secret-key-for-unit-tests-only",
        jwt_access_token_expire_minutes=30,
        jwt_refresh_token_expire_days=7,
    )


def test_create_and_decode_access_token(test_settings: Settings) -> None:
    user_id = uuid4()
    tenant_id = uuid4()
    token = create_access_token(
        user_id=user_id,
        tenant_id=tenant_id,
        username="admin",
        permissions=["user:read", "dataset:write"],
        settings=test_settings,
    )
    payload = decode_token(token, test_settings)
    assert payload.sub == str(user_id)
    assert payload.tenant_id == str(tenant_id)
    assert payload.username == "admin"
    assert payload.token_type == "access"
    assert "user:read" in payload.permissions


def test_create_and_decode_refresh_token(test_settings: Settings) -> None:
    user_id = uuid4()
    tenant_id = uuid4()
    token = create_refresh_token(
        user_id=user_id,
        tenant_id=tenant_id,
        username="admin",
        settings=test_settings,
    )
    payload = decode_token(token, test_settings)
    assert payload.token_type == "refresh"


def test_decode_invalid_token(test_settings: Settings) -> None:
    with pytest.raises(AuthenticationError):
        decode_token("invalid.token.here", test_settings)

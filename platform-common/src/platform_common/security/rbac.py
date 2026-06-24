"""RBAC 权限检查器。"""

from platform_common.exceptions import AuthorizationError


class RBACChecker:
    """基于权限码的 RBAC 检查。"""

    @staticmethod
    def has_permission(user_permissions: list[str], required: str) -> bool:
        """检查用户是否拥有指定权限。"""
        if "*" in user_permissions:
            return True
        if required in user_permissions:
            return True
        # 支持通配符，如 dataset:* 匹配 dataset:read
        resource = required.split(":")[0] if ":" in required else required
        return f"{resource}:*" in user_permissions

    @staticmethod
    def check_permissions(
        user_permissions: list[str],
        required_permissions: list[str],
        require_all: bool = True,
    ) -> None:
        """校验权限，不满足时抛出 AuthorizationError。"""
        if not required_permissions:
            return

        if require_all:
            missing = [
                p
                for p in required_permissions
                if not RBACChecker.has_permission(user_permissions, p)
            ]
            if missing:
                raise AuthorizationError(f"缺少权限: {', '.join(missing)}")
        else:
            has_any = any(
                RBACChecker.has_permission(user_permissions, p) for p in required_permissions
            )
            if not has_any:
                raise AuthorizationError(f"需要以下权限之一: {', '.join(required_permissions)}")

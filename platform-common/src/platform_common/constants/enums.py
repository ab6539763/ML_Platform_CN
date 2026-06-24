"""平台枚举常量定义。"""

from enum import StrEnum


class UserStatus(StrEnum):
    """用户状态。"""

    ACTIVE = "active"
    LOCKED = "locked"
    INACTIVE = "inactive"


class TenantStatus(StrEnum):
    """租户状态。"""

    ACTIVE = "active"
    SUSPENDED = "suspended"


class TrainingJobStatus(StrEnum):
    """训练任务状态。"""

    PENDING = "pending"
    QUEUED = "queued"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    CANCELLED = "cancelled"
    PAUSED = "paused"


class ModelStage(StrEnum):
    """模型阶段。"""

    NONE = "none"
    STAGING = "staging"
    PRODUCTION = "production"
    ARCHIVED = "archived"


class AuditAction(StrEnum):
    """审计操作类型。"""

    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    LOGIN = "login"
    LOGOUT = "logout"
    EXPORT = "export"

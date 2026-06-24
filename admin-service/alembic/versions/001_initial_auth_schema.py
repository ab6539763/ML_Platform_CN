"""初始认证 Schema 与种子数据

Revision ID: 001
Revises:
Create Date: 2026-06-24
"""

import uuid
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# 默认权限定义
DEFAULT_PERMISSIONS = [
    ("*", "全部权限", "*", "*"),
    ("user:read", "查看用户", "user", "read"),
    ("user:write", "管理用户", "user", "write"),
    ("dataset:read", "查看数据集", "dataset", "read"),
    ("dataset:write", "管理数据集", "dataset", "write"),
    ("training:read", "查看训练任务", "training", "read"),
    ("training:write", "管理训练任务", "training", "write"),
    ("model:read", "查看模型", "model", "read"),
    ("model:write", "管理模型", "model", "write"),
    ("admin:read", "查看系统管理", "admin", "read"),
    ("admin:write", "管理系统配置", "admin", "write"),
]


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS auth")

    op.create_table(
        "tenant",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(128), nullable=False, unique=True),
        sa.Column("code", sa.String(64), nullable=False, unique=True),
        sa.Column("status", sa.String(32), nullable=False, server_default="active"),
        sa.Column("config", postgresql.JSONB, nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        schema="auth",
    )

    op.create_table(
        "permission",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("code", sa.String(128), nullable=False, unique=True),
        sa.Column("name", sa.String(128), nullable=False),
        sa.Column("resource", sa.String(64), nullable=False),
        sa.Column("action", sa.String(32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        schema="auth",
    )

    op.create_table(
        "role",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("auth.tenant.id"), nullable=True),
        sa.Column("name", sa.String(64), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("is_system", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint("tenant_id", "name", name="uq_role_tenant_name"),
        schema="auth",
    )

    op.create_table(
        "user",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("auth.tenant.id"), nullable=False),
        sa.Column("username", sa.String(64), nullable=False),
        sa.Column("email", sa.String(256), nullable=False),
        sa.Column("password_hash", sa.String(256), nullable=False),
        sa.Column("display_name", sa.String(128), nullable=True),
        sa.Column("status", sa.String(32), nullable=False, server_default="active"),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("tenant_id", "username", name="uq_user_tenant_username"),
        sa.UniqueConstraint("tenant_id", "email", name="uq_user_tenant_email"),
        schema="auth",
    )
    op.create_index("ix_auth_user_tenant_id", "user", ["tenant_id"], schema="auth")

    op.create_table(
        "user_role",
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("auth.user.id"), primary_key=True),
        sa.Column("role_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("auth.role.id"), primary_key=True),
        schema="auth",
    )

    op.create_table(
        "role_permission",
        sa.Column("role_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("auth.role.id"), primary_key=True),
        sa.Column("permission_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("auth.permission.id"), primary_key=True),
        schema="auth",
    )

    op.create_table(
        "audit_log",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("auth.tenant.id"), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("auth.user.id"), nullable=True),
        sa.Column("action", sa.String(64), nullable=False),
        sa.Column("resource_type", sa.String(64), nullable=False),
        sa.Column("resource_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("detail", postgresql.JSONB, nullable=False, server_default="{}"),
        sa.Column("ip_address", postgresql.INET, nullable=True),
        sa.Column("trace_id", sa.String(64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        schema="auth",
    )
    op.create_index("ix_auth_audit_log_tenant_created", "audit_log", ["tenant_id", "created_at"], schema="auth")

    _seed_data()


def _seed_data() -> None:
    """插入默认租户、权限、角色和管理员用户。"""
    from passlib.context import CryptContext

    pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

    tenant_id = uuid.uuid4()
    admin_role_id = uuid.uuid4()
    admin_user_id = uuid.uuid4()

    op.execute(
        sa.text(
            "INSERT INTO auth.tenant (id, name, code, status, config) "
            "VALUES (:id, :name, :code, 'active', '{}')"
        ).bindparams(
            id=tenant_id,
            name="默认租户",
            code="default",
        )
    )

    permission_ids: dict[str, uuid.UUID] = {}
    for code, name, resource, action in DEFAULT_PERMISSIONS:
        perm_id = uuid.uuid4()
        permission_ids[code] = perm_id
        op.execute(
            sa.text(
                "INSERT INTO auth.permission (id, code, name, resource, action) "
                "VALUES (:id, :code, :name, :resource, :action)"
            ).bindparams(
                id=perm_id,
                code=code,
                name=name,
                resource=resource,
                action=action,
            )
        )

    op.execute(
        sa.text(
            "INSERT INTO auth.role (id, tenant_id, name, description, is_system) "
            "VALUES (:id, :tenant_id, 'admin', '系统管理员', true)"
        ).bindparams(id=admin_role_id, tenant_id=tenant_id)
    )

    for perm_id in permission_ids.values():
        op.execute(
            sa.text(
                "INSERT INTO auth.role_permission (role_id, permission_id) "
                "VALUES (:role_id, :perm_id)"
            ).bindparams(role_id=admin_role_id, perm_id=perm_id)
        )

    password_hash = pwd_context.hash("Admin@123456")
    op.execute(
        sa.text(
            "INSERT INTO auth.user (id, tenant_id, username, email, password_hash, display_name, status) "
            "VALUES (:id, :tenant_id, 'admin', 'admin@mlops.local', :password_hash, '系统管理员', 'active')"
        ).bindparams(
            id=admin_user_id,
            tenant_id=tenant_id,
            password_hash=password_hash,
        )
    )

    op.execute(
        sa.text(
            "INSERT INTO auth.user_role (user_id, role_id) VALUES (:user_id, :role_id)"
        ).bindparams(user_id=admin_user_id, role_id=admin_role_id)
    )


def downgrade() -> None:
    op.drop_table("audit_log", schema="auth")
    op.drop_table("role_permission", schema="auth")
    op.drop_table("user_role", schema="auth")
    op.drop_index("ix_auth_user_tenant_id", table_name="user", schema="auth")
    op.drop_table("user", schema="auth")
    op.drop_table("role", schema="auth")
    op.drop_table("permission", schema="auth")
    op.drop_table("tenant", schema="auth")
    op.execute("DROP SCHEMA IF EXISTS auth CASCADE")

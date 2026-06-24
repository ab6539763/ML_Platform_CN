"""数据与特征 Schema

Revision ID: 002
Revises: 001
Create Date: 2026-06-24
"""

import uuid
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS data")
    op.execute("CREATE SCHEMA IF NOT EXISTS feature")

    op.create_table(
        "project",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(128), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("owner_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("status", sa.String(32), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        schema="data",
    )
    op.create_index("ix_data_project_tenant_id", "project", ["tenant_id"], schema="data")

    op.create_table(
        "dataset",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("data.project.id"), nullable=False),
        sa.Column("name", sa.String(256), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("data_type", sa.String(32), nullable=False, server_default="tabular"),
        sa.Column("tags", postgresql.JSONB, nullable=False, server_default="[]"),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("project_id", "name", name="uq_dataset_project_name"),
        schema="data",
    )
    op.create_index("ix_data_dataset_tenant_id", "dataset", ["tenant_id"], schema="data")

    op.create_table(
        "dataset_version",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("dataset_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("data.dataset.id"), nullable=False),
        sa.Column("version", sa.String(32), nullable=False),
        sa.Column("parent_version_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("data.dataset_version.id"), nullable=True),
        sa.Column("storage_path", sa.String(512), nullable=False),
        sa.Column("file_format", sa.String(32), nullable=False),
        sa.Column("file_size_bytes", sa.BigInteger, nullable=True),
        sa.Column("row_count", sa.BigInteger, nullable=True),
        sa.Column("column_count", sa.Integer, nullable=True),
        sa.Column("schema_json", postgresql.JSONB, nullable=True),
        sa.Column("checksum", sa.String(128), nullable=True),
        sa.Column("status", sa.String(32), nullable=False, server_default="ready"),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint("dataset_id", "version", name="uq_dataset_version"),
        schema="data",
    )

    op.create_table(
        "data_quality_report",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("dataset_version_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("data.dataset_version.id"), nullable=False),
        sa.Column("report_type", sa.String(32), nullable=False, server_default="auto"),
        sa.Column("summary", postgresql.JSONB, nullable=False, server_default="{}"),
        sa.Column("statistics", postgresql.JSONB, nullable=False, server_default="{}"),
        sa.Column("correlation_matrix", postgresql.JSONB, nullable=True),
        sa.Column("issues", postgresql.JSONB, nullable=False, server_default="[]"),
        sa.Column("report_path", sa.String(512), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        schema="data",
    )

    op.create_table(
        "feature_pipeline",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(256), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("dag_definition", postgresql.JSONB, nullable=False),
        sa.Column("status", sa.String(32), nullable=False, server_default="draft"),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        schema="feature",
    )

    op.create_table(
        "feature_set",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("pipeline_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("feature.feature_pipeline.id"), nullable=False),
        sa.Column("dataset_version_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("storage_path", sa.String(512), nullable=False),
        sa.Column("feature_names", postgresql.JSONB, nullable=False, server_default="[]"),
        sa.Column("row_count", sa.BigInteger, nullable=True),
        sa.Column("status", sa.String(32), nullable=False, server_default="ready"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        schema="feature",
    )

    _seed_default_project()


def _seed_default_project() -> None:
    """为默认租户创建默认项目。"""
    conn = op.get_bind()
    result = conn.execute(sa.text("SELECT id FROM auth.tenant WHERE code = 'default' LIMIT 1"))
    row = result.fetchone()
    if row is None:
        return
    tenant_id = row[0]
    project_id = uuid.uuid4()
    conn.execute(
        sa.text(
            "INSERT INTO data.project (id, tenant_id, name, description, status) "
            "VALUES (:id, :tenant_id, '默认项目', '系统默认项目', 'active')"
        ),
        {"id": project_id, "tenant_id": tenant_id},
    )


def downgrade() -> None:
    op.drop_table("feature_set", schema="feature")
    op.drop_table("feature_pipeline", schema="feature")
    op.drop_table("data_quality_report", schema="data")
    op.drop_table("dataset_version", schema="data")
    op.drop_index("ix_data_dataset_tenant_id", table_name="dataset", schema="data")
    op.drop_table("dataset", schema="data")
    op.drop_index("ix_data_project_tenant_id", table_name="project", schema="data")
    op.drop_table("project", schema="data")
    op.execute("DROP SCHEMA IF EXISTS feature CASCADE")
    op.execute("DROP SCHEMA IF EXISTS data CASCADE")

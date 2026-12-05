"""folders + notebook favorites + folder association

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-05
Reversible; preserves existing records.
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "folders",
        sa.Column("id", sa.UUID(), primary_key=True),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.add_column("notebooks", sa.Column("is_favorite", sa.Boolean(), nullable=False, server_default=sa.text("false")))
    op.add_column("notebooks", sa.Column("folder_id", sa.UUID(), nullable=True))
    op.create_foreign_key("fk_notebooks_folder", "notebooks", "folders", ["folder_id"], ["id"], ondelete="SET NULL")
    op.create_index("ix_notebooks_folder_id", "notebooks", ["folder_id"])


def downgrade() -> None:
    op.drop_index("ix_notebooks_folder_id", table_name="notebooks")
    op.drop_constraint("fk_notebooks_folder", "notebooks", type_="foreignkey")
    op.drop_column("notebooks", "folder_id")
    op.drop_column("notebooks", "is_favorite")
    op.drop_table("folders")

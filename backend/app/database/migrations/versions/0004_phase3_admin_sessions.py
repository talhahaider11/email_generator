"""Add administrator session version for logout revocation.

Revision ID: 0004_phase3
Revises: 0003_phase2_prod
"""

from alembic import op
import sqlalchemy as sa


revision = "0004_phase3"
down_revision = "0003_phase2_prod"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "admins",
        sa.Column("session_version", sa.Integer(), nullable=False, server_default="0"),
    )


def downgrade() -> None:
    op.drop_column("admins", "session_version")

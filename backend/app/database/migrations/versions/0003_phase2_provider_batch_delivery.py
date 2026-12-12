"""Add batch state, delivery status and application settings.

Revision ID: 0003_phase2_prod
Revises: 0002_phase6
"""

from alembic import op
import sqlalchemy as sa


revision = "0003_phase2_prod"
down_revision = "0002_phase6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "email_accounts",
        sa.Column("delivery_status", sa.String(length=20), nullable=False, server_default="pending"),
    )
    op.add_column(
        "provisioning_jobs",
        sa.Column("processed_count", sa.Integer(), nullable=False, server_default="0"),
    )
    op.add_column(
        "provisioning_jobs",
        sa.Column("retry_count", sa.Integer(), nullable=False, server_default="0"),
    )
    op.add_column(
        "provisioning_jobs",
        sa.Column("pause_requested", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.add_column(
        "credential_deliveries",
        sa.Column("one_time_token_hash", sa.String(length=64), nullable=True),
    )
    op.add_column(
        "credential_deliveries",
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "credential_deliveries",
        sa.Column("opened_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_table(
        "application_settings",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("setting_key", sa.String(length=100), nullable=False),
        sa.Column("setting_value", sa.Text(), nullable=False),
        sa.Column("is_encrypted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("setting_key", name="uq_application_settings_key"),
    )


def downgrade() -> None:
    op.drop_table("application_settings")
    op.drop_column("credential_deliveries", "opened_at")
    op.drop_column("credential_deliveries", "expires_at")
    op.drop_column("credential_deliveries", "one_time_token_hash")
    op.drop_column("provisioning_jobs", "pause_requested")
    op.drop_column("provisioning_jobs", "retry_count")
    op.drop_column("provisioning_jobs", "processed_count")
    op.drop_column("email_accounts", "delivery_status")

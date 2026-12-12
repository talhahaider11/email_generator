"""Add customer reset fields, delivery and support models.

Revision ID: 0002_phase6
Revises: 0001_initial_phase2
"""

from alembic import op
import sqlalchemy as sa


revision = "0002_phase6"
down_revision = "0001_initial_phase2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "customers",
        sa.Column("password_reset_token_hash", sa.String(length=64), nullable=True),
    )
    op.add_column(
        "customers",
        sa.Column("password_reset_expires_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_table(
        "credential_deliveries",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("account_id", sa.Integer(), sa.ForeignKey("email_accounts.id"), nullable=False),
        sa.Column("customer_id", sa.Integer(), sa.ForeignKey("customers.id"), nullable=False),
        sa.Column("delivery_method", sa.String(length=50), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("encrypted_initial_password", sa.LargeBinary(), nullable=True),
        sa.Column("encryption_key_reference", sa.String(length=255), nullable=True),
        sa.Column("instructions", sa.Text(), nullable=True),
        sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index(
        "ix_credential_deliveries_customer",
        "credential_deliveries",
        ["customer_id"],
    )
    op.create_index(
        "ix_credential_deliveries_account",
        "credential_deliveries",
        ["account_id"],
    )
    op.create_table(
        "support_tickets",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("customer_id", sa.Integer(), sa.ForeignKey("customers.id"), nullable=False),
        sa.Column("subject", sa.String(length=200), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index(
        "ix_support_tickets_customer",
        "support_tickets",
        ["customer_id"],
    )
    op.create_index(
        "ix_support_tickets_status",
        "support_tickets",
        ["status"],
    )


def downgrade() -> None:
    op.drop_table("support_tickets")
    op.drop_table("credential_deliveries")
    op.drop_column("customers", "password_reset_expires_at")
    op.drop_column("customers", "password_reset_token_hash")

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, LargeBinary, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base
from app.models.mixins import TimestampMixin


class CredentialDelivery(TimestampMixin, Base):
    __tablename__ = "credential_deliveries"
    __table_args__ = (
        Index("ix_credential_deliveries_customer", "customer_id"),
        Index("ix_credential_deliveries_account", "account_id"),
    )

    account_id: Mapped[int] = mapped_column(ForeignKey("email_accounts.id"), nullable=False)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"), nullable=False)
    delivery_method: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)
    encrypted_initial_password: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    encryption_key_reference: Mapped[str | None] = mapped_column(String(255), nullable=True)
    instructions: Mapped[str | None] = mapped_column(Text, nullable=True)
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    one_time_token_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    opened_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

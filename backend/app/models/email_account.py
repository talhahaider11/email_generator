from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.mixins import TimestampMixin


class EmailAccount(TimestampMixin, Base):
    __tablename__ = "email_accounts"
    __table_args__ = (
        UniqueConstraint("email_address", name="uq_email_accounts_email_address"),
        Index("ix_email_accounts_status", "provisioning_status"),
        Index("ix_email_accounts_provider", "provider_id"),
    )

    email_address: Mapped[str] = mapped_column(String(320), nullable=False)
    display_name: Mapped[str] = mapped_column(String(200), nullable=False)
    provisioning_status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)
    activation_status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)
    external_account_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    provider_confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_error: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    delivery_status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)
    provider_id: Mapped[int] = mapped_column(ForeignKey("email_providers.id"), nullable=False)

    provider = relationship("EmailProvider", back_populates="accounts")
    assignments = relationship("AccountAssignment", back_populates="account")

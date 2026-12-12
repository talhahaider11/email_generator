from sqlalchemy import Boolean, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.mixins import TimestampMixin


class EmailProvider(TimestampMixin, Base):
    __tablename__ = "email_providers"
    __table_args__ = (
        UniqueConstraint("provider_key", name="uq_email_providers_provider_key"),
    )

    provider_key: Mapped[str] = mapped_column(String(50), nullable=False)
    display_name: Mapped[str] = mapped_column(String(100), nullable=False)
    login_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    credential_reference: Mapped[str | None] = mapped_column(String(500), nullable=True)
    configuration_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    accounts = relationship("EmailAccount", back_populates="provider")

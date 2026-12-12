from sqlalchemy import ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.mixins import TimestampMixin


class AccountAssignment(TimestampMixin, Base):
    __tablename__ = "account_assignments"
    __table_args__ = (
        UniqueConstraint("account_id", name="uq_account_assignments_account"),
        Index("ix_account_assignments_customer", "customer_id"),
    )

    account_id: Mapped[int] = mapped_column(ForeignKey("email_accounts.id"), nullable=False)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"), nullable=False)
    ownership_status: Mapped[str] = mapped_column(String(20), default="assigned", nullable=False)

    account = relationship("EmailAccount", back_populates="assignments")
    customer = relationship("Customer", back_populates="assignments")

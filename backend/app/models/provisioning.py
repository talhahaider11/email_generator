from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base
from app.models.mixins import TimestampMixin


class ProvisioningJob(TimestampMixin, Base):
    __tablename__ = "provisioning_jobs"
    __table_args__ = (Index("ix_provisioning_jobs_status", "status"),)

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)
    provider_id: Mapped[int] = mapped_column(ForeignKey("email_providers.id"), nullable=False)
    total_requested: Mapped[int] = mapped_column(Integer, nullable=False)
    succeeded_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    failed_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    processed_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    pause_requested: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class ProvisioningLog(TimestampMixin, Base):
    __tablename__ = "provisioning_logs"
    __table_args__ = (
        Index("ix_provisioning_logs_job", "job_id"),
        Index("ix_provisioning_logs_account", "account_id"),
    )

    job_id: Mapped[int] = mapped_column(ForeignKey("provisioning_jobs.id"), nullable=False)
    account_id: Mapped[int | None] = mapped_column(ForeignKey("email_accounts.id"), nullable=True)
    level: Mapped[str] = mapped_column(String(20), default="info", nullable=False)
    event: Mapped[str] = mapped_column(String(100), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)

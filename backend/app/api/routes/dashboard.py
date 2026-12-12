from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_admin
from app.database.connection import get_db
from app.models.admin import Admin
from app.models.customer import Customer
from app.models.email_account import EmailAccount
from app.models.provisioning import ProvisioningLog
from app.schemas.integration import DashboardResponse

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("", response_model=DashboardResponse)
def dashboard(
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
) -> DashboardResponse:
    del admin
    total = db.scalar(select(func.count()).select_from(EmailAccount)) or 0
    successful = db.scalar(
        select(func.count()).select_from(EmailAccount).where(
            EmailAccount.provisioning_status == "succeeded"
        )
    ) or 0
    failed = db.scalar(
        select(func.count()).select_from(EmailAccount).where(
            EmailAccount.provisioning_status == "failed"
        )
    ) or 0
    pending = db.scalar(
        select(func.count()).select_from(EmailAccount).where(
            EmailAccount.provisioning_status.in_(("pending", "provisioning"))
        )
    ) or 0
    customers = db.scalar(select(func.count()).select_from(Customer)) or 0
    today = datetime.now(timezone.utc).date()
    today_activity = db.scalar(
        select(func.count()).select_from(ProvisioningLog).where(
            func.date(ProvisioningLog.created_at) == today
        )
    ) or 0
    return DashboardResponse(
        total_accounts=total,
        successful_accounts=successful,
        failed_accounts=failed,
        pending_accounts=pending,
        total_customers=customers,
        today_activity=today_activity,
        distribution={
            "pending": pending,
            "succeeded": successful,
            "failed": failed,
        },
    )

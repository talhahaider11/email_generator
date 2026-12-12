from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_admin
from app.database.connection import get_db
from app.models.admin import Admin
from app.models.assignment import AccountAssignment
from app.models.audit import AuditLog
from app.models.email_account import EmailAccount
from app.schemas.integration import AccountResponse

router = APIRouter(prefix="/accounts", tags=["accounts"])


@router.get("", response_model=list[AccountResponse])
def list_accounts(
    search: str | None = Query(default=None, max_length=320),
    provisioning_status: str | None = Query(default=None, max_length=20),
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
) -> list[AccountResponse]:
    del admin
    statement = select(EmailAccount)
    if provisioning_status and provisioning_status != "all":
        statement = statement.where(
            EmailAccount.provisioning_status == provisioning_status.lower()
        )
    if search:
        pattern = f"%{search.strip().lower()}%"
        statement = statement.where(
            EmailAccount.email_address.ilike(pattern)
        )

    accounts = db.scalars(statement.order_by(EmailAccount.created_at.desc())).all()
    results = []
    for account in accounts:
        assignment = db.scalar(
            select(AccountAssignment).where(AccountAssignment.account_id == account.id)
        )
        customer_name = None
        customer_id = None
        if assignment is not None:
            customer_name = assignment.customer.full_name
            customer_id = assignment.customer_id
        results.append(
            AccountResponse(
                id=account.id,
                email_address=account.email_address,
                customer_name=customer_name,
                customer_id=customer_id,
                provider=account.provider.provider_key,
                provisioning_status=account.provisioning_status,
                activation_status=account.activation_status,
                created_at=account.created_at,
                delivery_status=account.delivery_status,
                provider_login_url=account.provider.login_url,
            )
        )
    return results


@router.post("/{account_id}/deactivate", response_model=AccountResponse)
def deactivate_account(
    account_id: int,
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
) -> AccountResponse:
    account = db.get(EmailAccount, account_id)
    if account is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")
    account.activation_status = "inactive"
    db.add(
        AuditLog(
            actor_type="admin",
            actor_id=admin.id,
            action="account.deactivate",
            entity_type="email_account",
            entity_id=account.id,
            details="Account activation status set to inactive",
        )
    )
    db.commit()
    db.refresh(account)

    assignment = db.scalar(
        select(AccountAssignment).where(AccountAssignment.account_id == account.id)
    )
    return AccountResponse(
        id=account.id,
        email_address=account.email_address,
        customer_name=assignment.customer.full_name if assignment else None,
        customer_id=assignment.customer_id if assignment else None,
        provider=account.provider.provider_key,
        provisioning_status=account.provisioning_status,
        activation_status=account.activation_status,
        created_at=account.created_at,
        delivery_status=account.delivery_status,
        provider_login_url=account.provider.login_url,
    )

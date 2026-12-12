from datetime import datetime, timedelta, timezone
from hashlib import sha256
from secrets import token_urlsafe

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_customer
from app.api.dependencies import get_current_admin
from app.core.security import (
    create_access_token,
    encrypt_sensitive,
    hash_password,
    verify_password,
)
from app.database.connection import get_db
from app.models.assignment import AccountAssignment
from app.models.audit import AuditLog
from app.models.customer import Customer
from app.models.delivery import CredentialDelivery
from app.models.support import SupportTicket
from app.schemas.phase6 import (
    AccountAssignmentCreate,
    CredentialDeliveryCreate,
    CustomerLogin,
    CustomerPasswordResetConfirm,
    CustomerPasswordResetRequest,
    DeliveryResponse,
    SupportTicketCreate,
    SupportTicketResponse,
)
from app.schemas.integration import AccountResponse

router = APIRouter(prefix="/customers", tags=["customer portal"])


@router.post("/portal/login")
def customer_login(payload: CustomerLogin, db: Session = Depends(get_db)) -> dict:
    customer = db.scalar(
        select(Customer).where(Customer.email == str(payload.email).lower())
    )
    if (
        customer is None
        or not customer.is_active
        or not customer.password_hash
        or not verify_password(payload.password, customer.password_hash)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    token = create_access_token(str(customer.id), "customer")
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in_minutes": 30,
    }


@router.post("/portal/reset-request")
def request_password_reset(
    payload: CustomerPasswordResetRequest,
    db: Session = Depends(get_db),
) -> dict:
    customer = db.scalar(
        select(Customer).where(Customer.email == str(payload.email).lower())
    )
    if customer is not None:
        reset_token = token_urlsafe(32)
        customer.password_reset_token_hash = sha256(reset_token.encode()).hexdigest()
        customer.password_reset_expires_at = datetime.now(timezone.utc) + timedelta(minutes=30)
        db.commit()
    # Deliberately generic: account existence is not disclosed.
    return {
        "detail": "If the account exists, password reset instructions have been prepared."
    }


@router.post("/portal/reset-confirm")
def confirm_password_reset(
    payload: CustomerPasswordResetConfirm,
    db: Session = Depends(get_db),
) -> dict:
    token_hash = sha256(payload.token.encode()).hexdigest()
    customer = db.scalar(
        select(Customer).where(Customer.password_reset_token_hash == token_hash)
    )
    if customer is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Reset token is invalid or expired",
        )
    expires_at = customer.password_reset_expires_at
    if expires_at is not None and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if (
        customer is None
        or expires_at is None
        or expires_at <= datetime.now(timezone.utc)
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Reset token is invalid or expired",
        )
    customer.password_hash = hash_password(payload.new_password)
    customer.password_reset_token_hash = None
    customer.password_reset_expires_at = None
    db.commit()
    return {"detail": "Password changed successfully"}


@router.get("/portal/me")
def customer_me(customer: Customer = Depends(get_current_customer)) -> dict:
    return {
        "id": customer.id,
        "customer_number": customer.customer_number,
        "full_name": customer.full_name,
        "email": customer.email,
        "is_active": customer.is_active,
    }


@router.get("/portal/accounts", response_model=list[AccountResponse])
def customer_accounts(
    customer: Customer = Depends(get_current_customer),
    db: Session = Depends(get_db),
) -> list[AccountResponse]:
    assignments = db.scalars(
        select(AccountAssignment).where(AccountAssignment.customer_id == customer.id)
    ).all()
    return [
        AccountResponse(
            id=assignment.account.id,
            email_address=assignment.account.email_address,
            customer_name=customer.full_name,
            customer_id=customer.id,
            provider=assignment.account.provider.provider_key,
            provisioning_status=assignment.account.provisioning_status,
            activation_status=assignment.account.activation_status,
            created_at=assignment.account.created_at,
            delivery_status=assignment.account.delivery_status,
            provider_login_url=assignment.account.provider.login_url,
        )
        for assignment in assignments
    ]


@router.post("/assignments")
def assign_account(
    payload: AccountAssignmentCreate,
    db: Session = Depends(get_db),
    admin=Depends(get_current_admin),
) -> dict:
    existing = db.scalar(
        select(AccountAssignment).where(AccountAssignment.account_id == payload.account_id)
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Account is already assigned",
        )
    assignment = AccountAssignment(
        account_id=payload.account_id,
        customer_id=payload.customer_id,
        ownership_status="assigned",
    )
    db.add(assignment)
    db.commit()
    db.refresh(assignment)
    db.add(
        AuditLog(
            actor_type="admin",
            actor_id=admin.id,
            action="account.assign",
            entity_type="account_assignment",
            entity_id=assignment.id,
            details=f"Account {payload.account_id} assigned to customer {payload.customer_id}",
        )
    )
    db.commit()
    return {"id": assignment.id, "account_id": payload.account_id, "customer_id": payload.customer_id}


@router.post("/deliveries", response_model=DeliveryResponse)
def create_credential_delivery(
    payload: CredentialDeliveryCreate,
    db: Session = Depends(get_db),
    admin=Depends(get_current_admin),
) -> DeliveryResponse:
    instructions = (
        "This delivery uses encrypted credential storage. "
        "Change the provider password immediately after first login. "
        "Configure account recovery and do not share credentials."
    )
    delivery = CredentialDelivery(
        account_id=payload.account_id,
        customer_id=payload.customer_id,
        delivery_method=payload.delivery_method,
        status="prepared",
        encrypted_initial_password=(
            encrypt_sensitive(payload.initial_password)
            if payload.initial_password
            else None
        ),
        encryption_key_reference="environment-derived-fkey-v1",
        instructions=instructions,
    )
    db.add(delivery)
    db.commit()
    db.refresh(delivery)
    db.add(
        AuditLog(
            actor_type="admin",
            actor_id=admin.id,
            action="credential.delivery_prepare",
            entity_type="credential_delivery",
            entity_id=delivery.id,
            details="Encrypted credential delivery prepared; password value omitted",
        )
    )
    db.commit()
    return DeliveryResponse(
        id=delivery.id,
        customer_id=delivery.customer_id,
        account_id=delivery.account_id,
        delivery_method=delivery.delivery_method,
        status=delivery.status,
        instructions=delivery.instructions,
        delivered_at=delivery.delivered_at,
    )


@router.post("/portal/support", response_model=SupportTicketResponse)
def create_support_ticket(
    payload: SupportTicketCreate,
    customer: Customer = Depends(get_current_customer),
    db: Session = Depends(get_db),
) -> SupportTicketResponse:
    ticket = SupportTicket(
        customer_id=customer.id,
        subject=payload.subject,
        message=payload.message,
        status="open",
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return SupportTicketResponse(
        id=ticket.id,
        customer_id=ticket.customer_id,
        subject=ticket.subject,
        message=ticket.message,
        status=ticket.status,
        created_at=ticket.created_at,
    )


@router.get("/portal/support", response_model=list[SupportTicketResponse])
def list_support_tickets(
    customer: Customer = Depends(get_current_customer),
    db: Session = Depends(get_db),
) -> list[SupportTicketResponse]:
    tickets = db.scalars(
        select(SupportTicket)
        .where(SupportTicket.customer_id == customer.id)
        .order_by(SupportTicket.created_at.desc())
    ).all()
    return [
        SupportTicketResponse(
            id=ticket.id,
            customer_id=ticket.customer_id,
            subject=ticket.subject,
            message=ticket.message,
            status=ticket.status,
            created_at=ticket.created_at,
        )
        for ticket in tickets
    ]

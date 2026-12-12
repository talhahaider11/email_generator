from datetime import datetime, timedelta, timezone
from hashlib import sha256
from secrets import token_urlsafe

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_admin
from app.core.security import decrypt_sensitive
from app.database.connection import get_db
from app.models.admin import Admin
from app.models.audit import AuditLog
from app.models.delivery import CredentialDelivery
from app.models.email_account import EmailAccount

router = APIRouter(prefix="/deliveries", tags=["secure delivery"])


@router.post("/{delivery_id}/secure-link")
def create_secure_delivery_link(
    delivery_id: int,
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
) -> dict:
    delivery = db.get(CredentialDelivery, delivery_id)
    if delivery is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Delivery not found")
    account = db.get(EmailAccount, delivery.account_id)
    if account is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assigned account not found")
    one_time_token = token_urlsafe(32)
    delivery.one_time_token_hash = sha256(one_time_token.encode()).hexdigest()
    delivery.expires_at = datetime.now(timezone.utc) + timedelta(minutes=30)
    delivery.status = "ready"
    account.delivery_status = "ready"
    db.commit()
    db.add(
        AuditLog(
            actor_type="admin",
            actor_id=admin.id,
            action="credential.delivery_link_create",
            entity_type="credential_delivery",
            entity_id=delivery.id,
            details="One-time delivery link created; token value omitted",
        )
    )
    db.commit()
    return {
        "delivery_id": delivery.id,
        "expires_at": delivery.expires_at,
        "one_time_token": one_time_token,
        "warning": "This token is shown once and must be delivered securely.",
    }


@router.post("/claim/{token}")
def claim_delivery(token: str, db: Session = Depends(get_db)) -> dict:
    token_hash = sha256(token.encode()).hexdigest()
    from sqlalchemy import select

    delivery = db.scalar(
        select(CredentialDelivery).where(
            CredentialDelivery.one_time_token_hash == token_hash
        )
    )
    if delivery is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Delivery link is invalid",
        )
    expires_at = delivery.expires_at
    if expires_at is not None and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if (
        delivery.opened_at is not None
        or delivery.status == "delivered"
        or expires_at is None
        or expires_at <= datetime.now(timezone.utc)
    ):
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail="Delivery link is expired or already used",
        )
    account = db.get(EmailAccount, delivery.account_id)
    if account is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")
    initial_password = None
    if delivery.encrypted_initial_password:
        initial_password = decrypt_sensitive(delivery.encrypted_initial_password)
    delivery.opened_at = datetime.now(timezone.utc)
    delivery.delivered_at = datetime.now(timezone.utc)
    delivery.status = "delivered"
    delivery.one_time_token_hash = None
    delivery.encrypted_initial_password = None
    account.delivery_status = "delivered"
    db.commit()
    return {
        "email_address": account.email_address,
        "provider_login_url": "",
        "initial_password": initial_password,
        "activation_status": account.activation_status,
        "password_change_required": True,
        "instructions": (
            delivery.instructions
            or "Change the initial password after login and configure account recovery."
        ),
    }

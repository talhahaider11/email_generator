import json
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_admin
from app.database.connection import get_db
from app.models.admin import Admin
from app.models.audit import AuditLog
from app.models.email_account import EmailAccount
from app.models.provider import EmailProvider
from app.models.provisioning import ProvisioningJob, ProvisioningLog
from app.providers.base import ProviderError
from app.providers.registry import create_provider_client
from app.schemas.providers import (
    AvailabilityRequest,
    ProviderCreate,
    ProviderResponse,
    ProvisionProviderRequest,
)

router = APIRouter(prefix="/providers", tags=["providers"])


def _provider_configuration(provider: EmailProvider) -> dict[str, Any]:
    configuration: dict[str, Any] = {}
    if provider.configuration_json:
        configuration.update(json.loads(provider.configuration_json))
    if provider.credential_reference:
        configuration["credential_reference"] = provider.credential_reference
    return configuration


@router.get("", response_model=list[ProviderResponse])
def list_providers(
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
) -> list[ProviderResponse]:
    del admin
    providers = db.scalars(
        select(EmailProvider).order_by(EmailProvider.display_name)
    ).all()
    return [
        ProviderResponse(
            id=provider.id,
            provider_key=provider.provider_key,
            display_name=provider.display_name,
            login_url=provider.login_url,
            credential_reference=provider.credential_reference,
            is_active=provider.is_active,
        )
        for provider in providers
    ]


@router.post("", response_model=ProviderResponse, status_code=status.HTTP_201_CREATED)
def create_provider(
    payload: ProviderCreate,
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
) -> ProviderResponse:
    provider = EmailProvider(
        provider_key=payload.provider_key,
        display_name=payload.display_name,
        login_url=payload.login_url,
        credential_reference=payload.credential_reference,
        configuration_json=json.dumps(payload.configuration),
        is_active=payload.is_active,
    )
    db.add(provider)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Provider key already exists",
        ) from exc
    db.refresh(provider)
    db.add(
        AuditLog(
            actor_type="admin",
            actor_id=admin.id,
            action="provider.configure",
            entity_type="email_provider",
            entity_id=provider.id,
            details=f"Configured provider {provider.provider_key}; secret values omitted",
        )
    )
    db.commit()
    return ProviderResponse(
        id=provider.id,
        provider_key=provider.provider_key,
        display_name=provider.display_name,
        login_url=provider.login_url,
        credential_reference=provider.credential_reference,
        is_active=provider.is_active,
    )


@router.post("/{provider_id}/availability")
def check_provider_availability(
    provider_id: int,
    payload: AvailabilityRequest,
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
) -> dict:
    del admin
    provider = db.get(EmailProvider, provider_id)
    if provider is None or not provider.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Provider not found or inactive",
        )
    try:
        client = create_provider_client(
            provider.provider_key,
            _provider_configuration(provider),
        )
        result = client.check_availability(payload.email_address)
        return {"available": result.available, "reason": result.reason}
    except ProviderError as exc:
        raise HTTPException(
            status_code=429 if exc.code == "quota_exceeded" else 400,
            detail={"code": exc.code, "message": str(exc), "retryable": exc.retryable},
        ) from exc


@router.put("/{provider_id}", response_model=ProviderResponse)
def update_provider(
    provider_id: int,
    payload: ProviderCreate,
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
) -> ProviderResponse:
    provider = db.get(EmailProvider, provider_id)
    if provider is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Provider not found")
    provider.provider_key = payload.provider_key
    provider.display_name = payload.display_name
    provider.login_url = payload.login_url
    provider.credential_reference = payload.credential_reference
    provider.configuration_json = json.dumps(payload.configuration)
    provider.is_active = payload.is_active
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Provider key already exists",
        ) from exc
    db.refresh(provider)
    db.add(
        AuditLog(
            actor_type="admin",
            actor_id=admin.id,
            action="provider.configure.update",
            entity_type="email_provider",
            entity_id=provider.id,
            details=f"Updated provider {provider.provider_key}; secret values omitted",
        )
    )
    db.commit()
    return ProviderResponse(
        id=provider.id,
        provider_key=provider.provider_key,
        display_name=provider.display_name,
        login_url=provider.login_url,
        credential_reference=provider.credential_reference,
        is_active=provider.is_active,
    )


@router.post("/provision")
def provision_provider_account(
    payload: ProvisionProviderRequest,
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
) -> dict:
    provider = db.get(EmailProvider, payload.provider_id)
    if provider is None or not provider.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Provider not found or inactive",
        )

    existing = db.scalar(
        select(EmailAccount).where(
            EmailAccount.email_address == payload.email_address.strip().lower()
        )
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email account already exists in the local database",
        )

    display_name = payload.display_name or f"{payload.first_name} {payload.last_name}"
    account = EmailAccount(
        email_address=payload.email_address.strip().lower(),
        display_name=display_name,
        provider_id=provider.id,
        provisioning_status="provisioning",
        activation_status="pending",
    )
    db.add(account)
    db.commit()
    db.refresh(account)

    job = ProvisioningJob(
        name=f"Provider account {account.email_address}",
        status="running",
        provider_id=provider.id,
        total_requested=1,
        succeeded_count=0,
        failed_count=0,
        started_at=datetime.now(timezone.utc),
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    try:
        client = create_provider_client(
            provider.provider_key,
            _provider_configuration(provider),
        )
        result = client.provision_user(
            email_address=account.email_address,
            display_name=display_name,
            first_name=payload.first_name,
            last_name=payload.last_name,
            initial_password=payload.initial_password,
        )
        if not result.confirmed or not result.external_account_id:
            raise RuntimeError("Provider did not confirm provisioning")

        account.external_account_id = result.external_account_id
        account.provider_confirmed_at = datetime.now(timezone.utc)
        account.provisioning_status = "succeeded"
        account.activation_status = "active"
        account.last_error = None
        job.status = "completed"
        job.completed_at = datetime.now(timezone.utc)
        job.succeeded_count = 1
        db.add(
            ProvisioningLog(
                job_id=job.id,
                account_id=account.id,
                level="info",
                event="provider_confirmed",
                message=(
                    f"Provider {provider.provider_key} confirmed external account "
                    f"{result.external_account_id}"
                ),
            )
        )
        for warning in result.warnings:
            db.add(
                ProvisioningLog(
                    job_id=job.id,
                    account_id=account.id,
                    level="warning",
                    event="provider_assignment_warning",
                    message=warning,
                )
            )
        db.commit()
        db.refresh(account)
        db.add(
            AuditLog(
                actor_type="admin",
                actor_id=admin.id,
                action="provider.account_create_confirmed",
                entity_type="email_account",
                entity_id=account.id,
                details=(
                    f"Provider {provider.provider_key} confirmed external account "
                    f"{result.external_account_id}"
                ),
            )
        )
        db.commit()
        return {
            "account_id": account.id,
            "email_address": account.email_address,
            "provisioning_status": account.provisioning_status,
            "activation_status": account.activation_status,
            "external_account_id": account.external_account_id,
            "provider_confirmed": True,
            "warnings": list(result.warnings),
        }
    except ProviderError as exc:
        account.provisioning_status = "failed"
        account.last_error = f"{exc.code}: {exc}"
        job.status = "failed"
        job.completed_at = datetime.now(timezone.utc)
        job.failed_count = 1
        db.add(
            ProvisioningLog(
                job_id=job.id,
                account_id=account.id,
                level="error",
                event=exc.code,
                message=account.last_error,
            )
        )
        db.commit()
        raise HTTPException(
            status_code=429 if exc.code == "quota_exceeded" else 400,
            detail={"code": exc.code, "message": str(exc), "retryable": exc.retryable},
        ) from exc
    except Exception as exc:
        account.provisioning_status = "failed"
        account.last_error = f"unexpected_error: {type(exc).__name__}"
        job.status = "failed"
        job.completed_at = datetime.now(timezone.utc)
        job.failed_count = 1
        db.add(
            ProvisioningLog(
                job_id=job.id,
                account_id=account.id,
                level="error",
                event="unexpected_error",
                message=account.last_error,
            )
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Provider provisioning failed unexpectedly",
        ) from exc

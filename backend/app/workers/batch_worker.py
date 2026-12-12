import threading
from datetime import datetime, timezone

from sqlalchemy import select

from app.database.connection import SessionLocal
from app.models.assignment import AccountAssignment
from app.models.audit import AuditLog
from app.models.delivery import CredentialDelivery
from app.models.email_account import EmailAccount
from app.models.provider import EmailProvider
from app.models.provisioning import ProvisioningJob, ProvisioningLog
from app.providers.base import ProviderError
from app.providers.registry import create_provider_client
from app.services.name_generator import NameGenerator
from app.core.security import encrypt_sensitive
from app.core.security import decrypt_sensitive
from app.models.settings import ApplicationSetting


controls: dict[int, str] = {}
locks: dict[int, threading.Lock] = {}


def set_control(job_id: int, action: str) -> None:
    controls[job_id] = action


def run_batch_job(job_id: int) -> None:
    lock = locks.setdefault(job_id, threading.Lock())
    if lock.locked():
        return
    with lock:
        from app.database.connection import get_database
        with SessionLocal() as db:
            job = db.get(ProvisioningJob, job_id)
            if job is None:
                return
            provider = db.get(EmailProvider, job.provider_id)
            if provider is None:
                job.status = "failed"
                job.error_summary = "Provider no longer exists"
                db.commit()
                return
            try:
                payload = job.error_summary or "{}"
                import json
                data = json.loads(payload)
            except Exception:
                data = {}

            identities = data.get("identities") or []
            if not identities:
                generator = NameGenerator()
                identities = generator.generate_unique_bulk(job.total_requested)

            domain = data.get("domain", "")
            setting = db.scalar(
                select(ApplicationSetting).where(
                    ApplicationSetting.setting_key == f"batch_job_{job_id}_initial_password"
                )
            )
            initial_password = (
                decrypt_sensitive(bytes.fromhex(setting.setting_value))
                if setting is not None
                else None
            )
            customer_id = data.get("customer_id")
            usernames = NameGenerator().generate_usernames(
                identities,
                occupied={
                    address.split("@", 1)[0]
                    for address in db.scalars(select(EmailAccount.email_address)).all()
                },
            )

            job.status = "running"
            job.started_at = datetime.now(timezone.utc)
            job.processed_count = 0
            db.commit()

            try:
                client = create_provider_client(
                    provider.provider_key,
                    json.loads(provider.configuration_json or "{}"),
                )
            except Exception as exc:
                job.status = "failed"
                job.error_summary = f"Provider configuration: {type(exc).__name__}"
                db.commit()
                return

            for identity, username in zip(identities, usernames, strict=True):
                control = controls.get(job_id)
                if control == "cancel":
                    job.status = "cancelled"
                    job.completed_at = datetime.now(timezone.utc)
                    db.commit()
                    return
                if control == "pause":
                    job.status = "paused"
                    db.commit()
                    while controls.get(job_id) == "pause":
                        import time
                        time.sleep(0.25)
                    if controls.get(job_id) == "cancel":
                        job.status = "cancelled"
                        job.completed_at = datetime.now(timezone.utc)
                        db.commit()
                        return
                    job.status = "running"

                email_address = f"{username}@{domain}".lower()
                existing = db.scalar(
                    select(EmailAccount).where(EmailAccount.email_address == email_address)
                )
                if existing is not None:
                    job.failed_count += 1
                    job.processed_count += 1
                    db.add(
                        ProvisioningLog(
                            job_id=job.id,
                            account_id=existing.id,
                            level="warning",
                            event="duplicate_account",
                            message=f"Skipped duplicate account {email_address}",
                        )
                    )
                    db.commit()
                    continue

                account = EmailAccount(
                    email_address=email_address,
                    display_name=identity["display_name"],
                    provider_id=provider.id,
                    provisioning_status="provisioning",
                    activation_status="pending",
                    delivery_status="pending",
                )
                db.add(account)
                db.commit()
                db.refresh(account)

                try:
                    result = client.provision_user(
                        email_address=email_address,
                        display_name=identity["display_name"],
                        first_name=identity["first_name"],
                        last_name=identity["last_name"],
                        initial_password=initial_password,
                    )
                    if not result.confirmed or not result.external_account_id:
                        raise RuntimeError("Provider did not confirm provisioning")
                    account.external_account_id = result.external_account_id
                    account.provider_confirmed_at = datetime.now(timezone.utc)
                    account.provisioning_status = "succeeded"
                    account.activation_status = "active"
                    account.delivery_status = "prepared"
                    job.succeeded_count += 1

                    if customer_id:
                        db.add(
                            AccountAssignment(
                                account_id=account.id,
                                customer_id=customer_id,
                                ownership_status="assigned",
                            )
                        )

                    if customer_id:
                        db.add(
                            CredentialDelivery(
                                account_id=account.id,
                                customer_id=customer_id,
                                delivery_method="secure_link",
                                status="prepared",
                                encrypted_initial_password=(
                                    encrypt_sensitive(initial_password)
                                    if initial_password
                                    else None
                                ),
                                encryption_key_reference="dedicated-credential-key-required",
                                instructions=(
                                    "Change your password after first login and configure account recovery."
                                ),
                            )
                        )
                    db.add(
                        ProvisioningLog(
                            job_id=job.id,
                            account_id=account.id,
                            level="info",
                            event="provider_confirmed",
                            message=f"Provider confirmed {email_address}",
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
                except ProviderError as exc:
                    account.provisioning_status = "failed"
                    account.last_error = f"{exc.code}: {exc}"
                    job.failed_count += 1
                    db.add(
                        ProvisioningLog(
                            job_id=job.id,
                            account_id=account.id,
                            level="error",
                            event=exc.code,
                            message=account.last_error,
                        )
                    )
                except Exception as exc:
                    account.provisioning_status = "failed"
                    account.last_error = f"unexpected_error: {type(exc).__name__}"
                    job.failed_count += 1
                    db.add(
                        ProvisioningLog(
                            job_id=job.id,
                            account_id=account.id,
                            level="error",
                            event="unexpected_error",
                            message=account.last_error,
                        )
                    )

                job.processed_count += 1
                db.commit()

            if controls.get(job_id) != "cancel":
                job.status = "completed"
                job.completed_at = datetime.now(timezone.utc)
                db.commit()

import json
import threading

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_admin
from app.database.connection import get_db
from app.models.admin import Admin
from app.models.audit import AuditLog
from app.models.provider import EmailProvider
from app.models.provisioning import ProvisioningJob, ProvisioningLog
from app.models.settings import ApplicationSetting
from app.core.security import encrypt_sensitive
from app.core.security import validate_password_policy
from app.schemas.batch import BatchControlRequest, BatchProvisionRequest
from app.workers.batch_worker import run_batch_job, set_control

router = APIRouter(prefix="/provisioning", tags=["batch provisioning"])


@router.post("/jobs")
def create_batch_job(
    payload: BatchProvisionRequest,
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
) -> dict:
    provider = db.get(EmailProvider, payload.provider_id)
    if provider is None or not provider.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Provider not found or inactive",
        )
    domain = payload.domain.strip().lower().rstrip(".")
    try:
        validate_password_policy(payload.initial_password)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    if "@" in domain or "/" in domain or "\\" in domain:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Authorized domain must not contain '@' or path characters",
        )

    identities = payload.identities
    if identities is not None:
        if len(identities) != payload.count:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Identities count must match batch count",
            )
        normalized = []
        for identity in identities:
            first_name = str(identity.get("first_name", "")).strip()
            last_name = str(identity.get("last_name", "")).strip()
            display_name = str(identity.get("display_name") or f"{first_name} {last_name}")
            if not first_name or not last_name:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Every identity requires first_name and last_name",
                )
            normalized.append(
                {
                    "first_name": first_name,
                    "last_name": last_name,
                    "display_name": display_name,
                }
            )
        identities = normalized

    job = ProvisioningJob(
        name=f"Batch provisioning {domain}",
        status="pending",
        provider_id=provider.id,
        total_requested=payload.count,
        succeeded_count=0,
        failed_count=0,
        processed_count=0,
        retry_count=0,
        pause_requested=False,
        error_summary=json.dumps(
            {
                "domain": domain,
                "customer_id": payload.customer_id,
                "identities": identities,
            }
        ),
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    db.add(
        ApplicationSetting(
            setting_key=f"batch_job_{job.id}_initial_password",
            setting_value=encrypt_sensitive(payload.initial_password).hex(),
            is_encrypted=True,
        )
    )
    db.add(
        AuditLog(
            actor_type="admin",
            actor_id=admin.id,
            action="provisioning.job.create",
            entity_type="provisioning_job",
            entity_id=job.id,
            details=(
                f"Created batch job {job.id} for {payload.count} accounts; "
                "initial password omitted"
            ),
        )
    )
    db.commit()
    set_control(job.id, "resume")
    thread = threading.Thread(
        target=run_batch_job,
        args=(job.id,),
        name=f"batch-provisioning-{job.id}",
        daemon=True,
    )
    thread.start()
    return {
        "job_id": job.id,
        "status": "running",
        "total_requested": job.total_requested,
        "processed_count": 0,
        "succeeded_count": 0,
        "failed_count": 0,
    }


@router.get("/jobs/{job_id}")
def get_batch_job(
    job_id: int,
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
) -> dict:
    del admin
    job = db.get(ProvisioningJob, job_id)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Provisioning job not found")
    logs = db.scalars(
        select(ProvisioningLog)
        .where(ProvisioningLog.job_id == job_id)
        .order_by(ProvisioningLog.created_at.desc())
        .limit(100)
    ).all()
    return {
        "job_id": job.id,
        "name": job.name,
        "status": job.status,
        "total_requested": job.total_requested,
        "processed_count": job.processed_count,
        "succeeded_count": job.succeeded_count,
        "failed_count": job.failed_count,
        "retry_count": job.retry_count,
        "started_at": job.started_at,
        "completed_at": job.completed_at,
        "error_summary": job.error_summary if job.status == "failed" else None,
        "logs": [
            {
                "created_at": log.created_at,
                "level": log.level,
                "event": log.event,
                "message": log.message,
            }
            for log in logs
        ],
    }


@router.post("/jobs/{job_id}/control")
def control_batch_job(
    job_id: int,
    payload: BatchControlRequest,
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
) -> dict:
    job = db.get(ProvisioningJob, job_id)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Provisioning job not found")
    if payload.action == "pause":
        job.pause_requested = True
        job.status = "paused"
        set_control(job_id, "pause")
    elif payload.action == "resume":
        job.pause_requested = False
        job.status = "running"
        set_control(job_id, "resume")
    elif payload.action == "cancel":
        set_control(job_id, "cancel")
        job.status = "cancelled"
    elif payload.action == "retry":
        job.retry_count += 1
        job.status = "running"
        job.completed_at = None
        set_control(job_id, "resume")
        thread = threading.Thread(
            target=run_batch_job,
            args=(job_id,),
            name=f"batch-retry-{job_id}",
            daemon=True,
        )
        thread.start()
    db.commit()
    db.add(
        AuditLog(
            actor_type="admin",
            actor_id=admin.id,
            action=f"provisioning.job.{payload.action}",
            entity_type="provisioning_job",
            entity_id=job.id,
            details=f"Provisioning job {job.id} action: {payload.action}",
        )
    )
    db.commit()
    return {"job_id": job.id, "status": job.status, "action": payload.action}

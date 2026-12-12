from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_admin
from app.core.security import hash_password, validate_password_policy
from app.database.connection import get_db
from app.models.admin import Admin
from app.models.audit import AuditLog
from app.schemas.admins import AdminCreate, AdminResponse, AdminUpdate

router = APIRouter(prefix="/admins", tags=["administrators"])


def require_super_admin(admin: Admin) -> None:
    if admin.role != "super_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Super administrator permission required",
        )


@router.get("", response_model=list[AdminResponse])
def list_admins(
    db: Session = Depends(get_db),
    current: Admin = Depends(get_current_admin),
) -> list[AdminResponse]:
    require_super_admin(current)
    admins = db.scalars(select(Admin).order_by(Admin.username)).all()
    return [
        AdminResponse(
            id=admin.id,
            username=admin.username,
            full_name=admin.full_name,
            role=admin.role,
            is_active=admin.is_active,
        )
        for admin in admins
    ]


@router.post("", response_model=AdminResponse, status_code=status.HTTP_201_CREATED)
def create_admin(
    payload: AdminCreate,
    db: Session = Depends(get_db),
    current: Admin = Depends(get_current_admin),
) -> AdminResponse:
    require_super_admin(current)
    try:
        validate_password_policy(payload.password)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    admin = Admin(
        username=payload.username.strip().lower(),
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role=payload.role,
        is_active=payload.is_active,
    )
    db.add(admin)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Admin username already exists") from exc
    db.refresh(admin)
    db.add(
        AuditLog(
            actor_type="admin",
            actor_id=current.id,
            action="admin.create",
            entity_type="admin",
            entity_id=admin.id,
            details=f"Created administrator {admin.username}",
        )
    )
    db.commit()
    return AdminResponse(
        id=admin.id,
        username=admin.username,
        full_name=admin.full_name,
        role=admin.role,
        is_active=admin.is_active,
    )


@router.put("/{admin_id}", response_model=AdminResponse)
def update_admin(
    admin_id: int,
    payload: AdminUpdate,
    db: Session = Depends(get_db),
    current: Admin = Depends(get_current_admin),
) -> AdminResponse:
    require_super_admin(current)
    admin = db.get(Admin, admin_id)
    if admin is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Administrator not found")
    if payload.full_name is not None:
        admin.full_name = payload.full_name.strip()
    if payload.password is not None:
        try:
            validate_password_policy(payload.password)
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
        admin.password_hash = hash_password(payload.password)
        admin.session_version += 1
    if payload.role is not None:
        admin.role = payload.role
    if payload.is_active is not None:
        admin.is_active = payload.is_active
        if not payload.is_active:
            admin.session_version += 1
    db.commit()
    db.refresh(admin)
    db.add(
        AuditLog(
            actor_type="admin",
            actor_id=current.id,
            action="admin.update",
            entity_type="admin",
            entity_id=admin.id,
            details=f"Updated administrator {admin.username}",
        )
    )
    db.commit()
    return AdminResponse(
        id=admin.id,
        username=admin.username,
        full_name=admin.full_name,
        role=admin.role,
        is_active=admin.is_active,
    )

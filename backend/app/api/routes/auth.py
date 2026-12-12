from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import create_access_token, verify_password
from app.api.dependencies import get_current_admin
from app.database.connection import get_db
from app.models.admin import Admin
from app.schemas.auth import CurrentUserResponse, LoginRequest, TokenResponse
from app.models.audit import AuditLog

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    admin = db.scalar(select(Admin).where(Admin.username == payload.username))
    if admin is None or not admin.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )
    if not verify_password(payload.password, admin.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )
    settings = get_settings()
    token = create_access_token(str(admin.id), admin.role, admin.session_version)
    return TokenResponse(
        access_token=token,
        expires_in_minutes=settings.access_token_expire_minutes,
    )


@router.get("/me", response_model=CurrentUserResponse)
def me(admin: Admin = Depends(get_current_admin)) -> CurrentUserResponse:
    return CurrentUserResponse(
        id=admin.id,
        username=admin.username,
        full_name=admin.full_name,
        role=admin.role,
    )


@router.post("/logout")
def logout(
    admin: Admin = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> dict:
    admin.session_version += 1
    db.commit()
    db.add(
        AuditLog(
            actor_type="admin",
            actor_id=admin.id,
            action="admin.logout.revoke",
            entity_type="admin",
            entity_id=admin.id,
            details="All active admin sessions revoked",
        )
    )
    db.commit()
    return {"detail": "All active sessions were revoked"}

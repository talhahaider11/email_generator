from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_admin
from app.core.security import decrypt_sensitive, encrypt_sensitive
from app.database.connection import get_db
from app.models.admin import Admin
from app.models.audit import AuditLog
from app.models.settings import ApplicationSetting
from pydantic import BaseModel, Field

router = APIRouter(prefix="/settings", tags=["settings"])


class SettingsUpdate(BaseModel):
    provider_id: int | None = Field(default=None, gt=0)
    authorized_domains: list[str] = Field(default_factory=list)
    initial_password: str | None = Field(default=None, min_length=12, max_length=200)
    default_batch_size: int = Field(default=25, ge=1, le=1000)
    export_location: str | None = Field(default=None, max_length=500)
    theme: str = Field(default="dark", pattern=r"^(dark|light)$")


@router.get("")
def get_settings(
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
) -> dict:
    del admin
    keys = (
        "provider_id",
        "authorized_domains",
        "default_batch_size",
        "export_location",
        "theme",
        "initial_password_configured",
    )
    values = {}
    settings = db.scalars(select(ApplicationSetting).where(ApplicationSetting.setting_key.in_(keys))).all()
    for setting in settings:
        if setting.setting_key == "authorized_domains":
            import json
            values[setting.setting_key] = json.loads(setting.setting_value)
        elif setting.setting_key in ("provider_id", "default_batch_size"):
            values[setting.setting_key] = int(setting.setting_value)
        else:
            values[setting.setting_key] = setting.setting_value
    values["initial_password_configured"] = str(
        db.scalar(
            select(ApplicationSetting).where(
                ApplicationSetting.setting_key == "initial_password"
            )
        ) is not None
    ).lower()
    values.setdefault("authorized_domains", [])
    values.setdefault("default_batch_size", 25)
    values.setdefault("theme", "dark")
    values.pop("initial_password", None)
    return values


@router.put("")
def update_settings(
    payload: SettingsUpdate,
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
) -> dict:
    import json

    values: dict[str, tuple[str, bool]] = {
        "authorized_domains": (json.dumps(payload.authorized_domains), False),
        "default_batch_size": (str(payload.default_batch_size), False),
        "export_location": (payload.export_location or "", False),
        "theme": (payload.theme, False),
    }
    if payload.provider_id is not None:
        values["provider_id"] = (str(payload.provider_id), False)
    if payload.initial_password:
        values["initial_password"] = (
            encrypt_sensitive(payload.initial_password).hex(),
            True,
        )

    for key, (value, encrypted) in values.items():
        setting = db.scalar(
            select(ApplicationSetting).where(ApplicationSetting.setting_key == key)
        )
        if setting is None:
            db.add(
                ApplicationSetting(
                    setting_key=key,
                    setting_value=value,
                    is_encrypted=encrypted,
                )
            )
        else:
            setting.setting_value = value
            setting.is_encrypted = encrypted
    db.commit()
    db.add(
        AuditLog(
            actor_type="admin",
            actor_id=admin.id,
            action="settings.update",
            entity_type="application_settings",
            entity_id=None,
            details="Application settings updated; initial password omitted",
        )
    )
    db.commit()
    return get_settings(db=db, admin=admin)

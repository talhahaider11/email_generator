from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_admin
from app.database.connection import get_db
from app.models.admin import Admin
from app.models.audit import AuditLog
from app.services.backup_service import create_database_backup, restore_sqlite_database

router = APIRouter(prefix="/security", tags=["security"])


def _require_super_admin(admin: Admin) -> None:
    if admin.role != "super_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Database backup and restore require super administrator access",
        )


@router.post("/backup")
def create_backup(
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
) -> dict:
    _require_super_admin(admin)
    try:
        backup_path, database_target = create_database_backup()
    except (ValueError, FileNotFoundError, OSError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    db.add(
        AuditLog(
            actor_type="admin",
            actor_id=admin.id,
            action="database.backup",
            entity_type="database",
            entity_id=None,
            details=f"Encrypted-at-storage backup created at {backup_path.name}",
        )
    )
    db.commit()
    return {
        "backup_file": backup_path.name,
        "database_target": "sqlite" if database_target.startswith("sqlite") else "postgresql",
        "warning": "Store the backup securely. It contains sensitive application data.",
    }


@router.get("/backup/{filename}")
def download_backup(
    filename: str,
    admin: Admin = Depends(get_current_admin),
) -> FileResponse:
    _require_super_admin(admin)
    if Path(filename).name != filename or not filename.endswith(".db"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid backup filename")
    from app.core.config import get_settings

    backup_path = Path(get_settings().backup_directory) / filename
    if not backup_path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Backup not found")
    return FileResponse(
        backup_path,
        media_type="application/octet-stream",
        filename=filename,
        headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
    )


@router.post("/restore")
def restore_backup(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
) -> dict:
    _require_super_admin(admin)
    if not file.filename or not file.filename.lower().endswith(".db"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Restore file must be a SQLite .db backup")
    content = file.file.read(500_000_000)
    if not content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Restore file is empty")
    try:
        restore_sqlite_database(content)
    except (ValueError, OSError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    db.add(
        AuditLog(
            actor_type="admin",
            actor_id=admin.id,
            action="database.restore",
            entity_type="database",
            entity_id=None,
            details="SQLite database restore was validated and applied",
        )
    )
    db.commit()
    return {"detail": "Database restore completed successfully"}

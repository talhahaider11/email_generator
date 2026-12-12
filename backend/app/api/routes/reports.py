from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_admin
from app.database.connection import get_db
from app.models.admin import Admin
from app.models.audit import AuditLog
from app.services.report_service import build_report_rows, export_report

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/export")
def export_accounts_report(
    format: Literal["csv", "xlsx"] = Query(default="csv"),
    report_type: Literal["all", "successful", "failed", "date"] = Query(default="all"),
    customer_id: int | None = Query(default=None, gt=0),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
) -> Response:
    if date_from is not None and date_to is not None and date_from > date_to:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="date_from cannot be after date_to",
        )

    rows = build_report_rows(
        db,
        report_type=report_type,
        customer_id=customer_id,
        date_from=date_from,
        date_to=date_to,
    )
    content, media_type = export_report(rows, format=format)
    suffix = "csv" if format == "csv" else "xlsx"
    db.add(
        AuditLog(
            actor_type="admin",
            actor_id=admin.id,
            action="report.export",
            entity_type="report",
            entity_id=None,
            details=(
                f"Exported {len(rows)} account rows as {suffix}; "
                f"report_type={report_type}; customer_id={customer_id or 'all'}"
            ),
        )
    )
    db.commit()

    filename = f"account_report_{date.today().isoformat()}.{suffix}"
    return Response(
        content=content,
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )

"""Report generation for authorized administrator exports."""

from datetime import date, datetime
from io import BytesIO

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.assignment import AccountAssignment
from app.models.email_account import EmailAccount


REPORT_COLUMNS = [
    "Customer Name",
    "Customer ID",
    "Email Address",
    "Provider",
    "Provisioning Status",
    "Activation Status",
    "Creation Date",
]


def build_report_rows(
    db: Session,
    *,
    report_type: str = "all",
    customer_id: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
) -> list[dict]:
    statement = select(EmailAccount)
    if report_type == "successful":
        statement = statement.where(EmailAccount.provisioning_status == "succeeded")
    elif report_type == "failed":
        statement = statement.where(EmailAccount.provisioning_status == "failed")

    if date_from is not None:
        statement = statement.where(EmailAccount.created_at >= datetime.combine(date_from, datetime.min.time()))
    if date_to is not None:
        statement = statement.where(EmailAccount.created_at < datetime.combine(date_to, datetime.max.time()))

    accounts = db.scalars(statement.order_by(EmailAccount.created_at.desc())).all()
    rows: list[dict] = []
    for account in accounts:
        assignment = db.scalar(
            select(AccountAssignment).where(AccountAssignment.account_id == account.id)
        )
        assigned_customer_id = assignment.customer_id if assignment else None
        if customer_id is not None and assigned_customer_id != customer_id:
            continue
        customer_name = assignment.customer.full_name if assignment else ""
        rows.append(
            {
                "Customer Name": customer_name,
                "Customer ID": assigned_customer_id or "",
                "Email Address": account.email_address,
                "Provider": account.provider.provider_key,
                "Provisioning Status": account.provisioning_status,
                "Activation Status": account.activation_status,
                "Creation Date": (
                    account.created_at.isoformat() if account.created_at else ""
                ),
            }
        )
    return rows


def export_report(
    rows: list[dict],
    *,
    format: str,
) -> tuple[bytes, str]:
    frame = pd.DataFrame(rows, columns=REPORT_COLUMNS)
    if format == "xlsx":
        output = BytesIO()
        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            frame.to_excel(writer, sheet_name="Provisioning Report", index=False)
        return output.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    return frame.to_csv(index=False).encode("utf-8-sig"), "text/csv; charset=utf-8"

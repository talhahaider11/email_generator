"""Reporting and export screen."""

import csv
import os
from pathlib import Path

from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
from PySide6.QtWidgets import QFileDialog

from app.components.data_table import DataTable
from app.components.page_header import PageHeader
from app.dialogs.confirm import notify


class ReportsScreen(QWidget):
    def __init__(self, api_client) -> None:
        super().__init__()
        self.api_client = api_client
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 24)
        layout.addWidget(PageHeader("Reports", "Generate protected customer and provisioning reports"))

        toolbar = QHBoxLayout()
        self.report_type = QComboBox()
        self.report_type.addItems(
            ["All Accounts", "Successful Provisioning", "Failed Provisioning", "Date-wise"]
        )
        self.format = QComboBox()
        self.format.addItems(["CSV", "Excel (.xlsx)"])
        self.customer_id = QLineEdit()
        self.customer_id.setPlaceholderText("Customer ID (optional)")
        self.date_from = QLineEdit()
        self.date_from.setPlaceholderText("From YYYY-MM-DD")
        self.date_to = QLineEdit()
        self.date_to.setPlaceholderText("To YYYY-MM-DD")
        export_csv = QPushButton("Export CSV")
        export_csv.setObjectName("Primary")
        export_csv.clicked.connect(self.export_csv)
        export_csv.setText("Download Report")
        toolbar.addWidget(QLabel("Report"))
        toolbar.addWidget(self.report_type)
        toolbar.addWidget(QLabel("Format"))
        toolbar.addWidget(self.format)
        toolbar.addWidget(self.customer_id)
        toolbar.addWidget(self.date_from)
        toolbar.addWidget(self.date_to)
        toolbar.addStretch()
        toolbar.addWidget(export_csv)
        layout.addLayout(toolbar)

        self.table = DataTable(
            ["Report Type", "Email", "Customer", "Status", "Date"]
        )
        layout.addWidget(self.table)

    def export_csv(self) -> None:
        report_type_text = self.report_type.currentText()
        if report_type_text == "Successful Provisioning":
            report_type = "successful"
        elif report_type_text == "Failed Provisioning":
            report_type = "failed"
        else:
            report_type = "date" if report_type_text == "Date-wise" else "all"

        params: dict[str, str | int] = {
            "report_type": report_type,
            "format": "xlsx" if self.format.currentText().startswith("Excel") else "csv",
        }
        if self.customer_id.text().strip():
            try:
                params["customer_id"] = int(self.customer_id.text().strip())
            except ValueError:
                notify(self, "Invalid Customer ID", "Customer ID must be a positive integer.", error=True)
                return
        if self.date_from.text().strip():
            params["date_from"] = self.date_from.text().strip()
        if self.date_to.text().strip():
            params["date_to"] = self.date_to.text().strip()

        status_code, content, headers = self.api_client.download(
            "/api/v1/reports/export",
            params=params,
            timeout=60,
        )
        if status_code != 200:
            detail = headers.get("detail") or f"Report export failed (HTTP {status_code})."
            notify(self, "Report failed", detail, error=True)
            return
        extension = "xlsx" if params["format"] == "xlsx" else "csv"
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export report",
            f"{report_type_text.lower().replace(' ', '_')}.{extension}",
            "Excel (*.xlsx)" if extension == "xlsx" else "CSV (*.csv)",
        )
        if not file_path:
            return
        Path(file_path).parent.mkdir(parents=True, exist_ok=True)
        try:
            Path(file_path).write_bytes(content)
            os.chmod(file_path, 0o600)
        except OSError as exc:
            notify(self, "Report export failed", str(exc), error=True)
            return

        rows_status, rows = self.api_client.request(
            "GET",
            "/api/v1/accounts",
            params={
                "search": None,
                "provisioning_status": (
                    "succeeded"
                    if report_type == "successful"
                    else "failed"
                    if report_type == "failed"
                    else None
                ),
            },
        )
        if rows_status == 200:
            self.table.set_rows(
                [
                    [
                        report_type_text,
                        item.get("email_address", ""),
                        item.get("customer_name") or "",
                        item.get("provisioning_status", ""),
                        item.get("created_at", ""),
                    ]
                    for item in rows
                ]
            )
        notify(self, "Report exported", f"Protected report saved: {file_path}")

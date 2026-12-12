"""Email account list and status screen."""

from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.components.data_table import DataTable
from app.components.page_header import PageHeader
from app.dialogs.confirm import confirm
from app.dialogs.confirm import notify


class AccountsScreen(QWidget):
    def __init__(self, api_client) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 24)
        layout.addWidget(PageHeader("Email Accounts", "Search, filter and manage provisioned accounts"))

        toolbar = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search customer or email")
        self.search.textChanged.connect(self.filter_rows)
        self.status_filter = QComboBox()
        self.status_filter.addItems(["All", "pending", "provisioning", "succeeded", "failed"])
        self.status_filter.currentTextChanged.connect(self.filter_rows)
        refresh = QPushButton("Refresh")
        refresh.clicked.connect(self.refresh)
        deactivate = QPushButton("Deactivate")
        deactivate.setObjectName("Danger")
        deactivate.clicked.connect(self.deactivate_selected)
        toolbar.addWidget(self.search)
        toolbar.addWidget(self.status_filter)
        toolbar.addStretch()
        toolbar.addWidget(refresh)
        toolbar.addWidget(deactivate)
        layout.addLayout(toolbar)

        self.table = DataTable(
            ["Customer Name", "Email Address", "Provider", "Provisioning", "Activation", "Delivery", "Created", "Customer ID"]
        )
        layout.addWidget(self.table)
        self.rows: list[list[str]] = []

    def refresh(self) -> None:
        status_code, payload = self.api_client.request(
            "GET",
            "/api/v1/accounts",
            params={
                "search": self.search.text().strip() or None,
                "provisioning_status": (
                    self.status_filter.currentText()
                    if self.status_filter.currentText() != "All"
                    else None
                ),
            },
        )
        if status_code != 200:
            notify(self, "Refresh failed", self.api_client.error_message(status_code, payload), error=True)
            return
        items = payload if isinstance(payload, list) else payload.get("items", [])
        self.rows = [
            [
                item.get("customer_name", ""),
                item.get("email_address", ""),
                item.get("provider", ""),
                item.get("provisioning_status", ""),
                item.get("activation_status", ""),
                item.get("delivery_status", ""),
                item.get("created_at", ""),
                item.get("customer_id", ""),
            ]
            for item in items
        ]
        self.filter_rows()

    def filter_rows(self) -> None:
        query = self.search.text().strip().casefold()
        status = self.status_filter.currentText()
        filtered = [
            row
            for row in self.rows
            if (status == "All" or status.casefold() in row[3].casefold())
            and (not query or query in " ".join(row).casefold())
        ]
        self.table.set_rows(filtered)

    def deactivate_selected(self) -> None:
        row = self.table.currentRow()
        if row < 0:
            notify(self, "No account selected", "Select an account row first.")
            return
        email_item = self.table.item(row, 1)
        email_address = email_item.text() if email_item else ""
        if not confirm(self, "Deactivate account", f"Deactivate {email_address}?"):
            return
        row_data = self.rows[row] if row < len(self.rows) else None
        if not row_data:
            notify(self, "Deactivation failed", "Unable to identify the selected account.")
            return
        account_id = None
        status_code, payload = self.api_client.request(
            "GET",
            "/api/v1/accounts",
            params={"search": email_address},
        )
        if status_code == 200:
            for item in payload:
                if item.get("email_address") == email_address:
                    account_id = item.get("id")
                    break
        if account_id is None:
            notify(self, "Deactivation failed", "The account was not found in the backend.")
            return
        status_code, payload = self.api_client.request(
            "POST",
            f"/api/v1/accounts/{account_id}/deactivate",
        )
        if status_code != 200:
            notify(self, "Deactivation failed", self.api_client.error_message(status_code, payload), error=True)
            return
        notify(self, "Account updated", f"{email_address} is now inactive.")
        self.refresh()

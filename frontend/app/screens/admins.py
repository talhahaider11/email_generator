from PySide6.QtWidgets import (
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.components.data_table import DataTable
from app.components.page_header import PageHeader
from app.dialogs.confirm import confirm, notify


class AdminsScreen(QWidget):
    def __init__(self, api_client) -> None:
        super().__init__()
        self.api_client = api_client
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 24)
        layout.addWidget(PageHeader("Administrators", "Manage administrator roles and active sessions"))

        toolbar = QHBoxLayout()
        refresh = QPushButton("Refresh")
        refresh.clicked.connect(self.refresh)
        revoke = QPushButton("Deactivate / Revoke")
        revoke.setObjectName("Danger")
        revoke.clicked.connect(self.deactivate_selected)
        toolbar.addStretch()
        toolbar.addWidget(refresh)
        toolbar.addWidget(revoke)
        layout.addLayout(toolbar)

        self.table = DataTable(["ID", "Username", "Full Name", "Role", "Active"])
        layout.addWidget(self.table)

    def refresh(self) -> None:
        status_code, payload = self.api_client.request("GET", "/api/v1/admins")
        if status_code != 200:
            notify(self, "Refresh failed", self.api_client.error_message(status_code, payload), error=True)
            return
        self.table.set_rows(
            [
                [
                    item["id"],
                    item["username"],
                    item["full_name"],
                    item["role"],
                    "Yes" if item["is_active"] else "No",
                ]
                for item in payload
            ]
        )

    def deactivate_selected(self) -> None:
        row = self.table.currentRow()
        if row < 0:
            notify(self, "Administrator required", "Select an administrator row.")
            return
        admin_id = int(self.table.item(row, 0).text())
        username = self.table.item(row, 1).text()
        if not confirm(self, "Deactivate administrator", f"Deactivate {username} and revoke sessions?"):
            return
        status_code, payload = self.api_client.request(
            "PUT",
            f"/api/v1/admins/{admin_id}",
            json={"is_active": False},
        )
        if status_code != 200:
            notify(self, "Administrator update failed", self.api_client.error_message(status_code, payload), error=True)
            return
        notify(self, "Administrator updated", f"{username} was deactivated.")
        self.refresh()

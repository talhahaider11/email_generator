"""Audit and activity log screen."""

from PySide6.QtWidgets import (
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.components.data_table import DataTable
from app.components.page_header import PageHeader
from app.dialogs.confirm import notify


class ActivityLogsScreen(QWidget):
    def __init__(self, api_client) -> None:
        super().__init__()
        self.api_client = api_client
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 24)
        layout.addWidget(PageHeader("Activity Logs", "Review administrator actions and provisioning events"))

        toolbar = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search activity")
        self.search.textChanged.connect(self.refresh)
        refresh = QPushButton("Refresh")
        refresh.clicked.connect(self.refresh)
        toolbar.addWidget(self.search)
        toolbar.addStretch()
        toolbar.addWidget(refresh)
        layout.addLayout(toolbar)

        self.table = DataTable(["Time", "Actor", "Action", "Entity", "Details"])
        layout.addWidget(self.table)

    def refresh(self) -> None:
        status_code, payload = self.api_client.request(
            "GET",
            "/api/v1/audit",
            params={"limit": 100},
        )
        if status_code != 200:
            self.table.set_rows([])
            notify(self, "Refresh failed", self.api_client.error_message(status_code, payload), error=True)
            return
        rows = []
        query = self.search.text().strip().casefold()
        for item in payload:
            row = [
                str(item.get("created_at", "")),
                f"{item.get('actor_type', '')}:{item.get('actor_id', '')}",
                item.get("action", ""),
                f"{item.get('entity_type', '')}:{item.get('entity_id', '')}",
                item.get("details") or "",
            ]
            if not query or query in " ".join(row).casefold():
                rows.append(row)
        self.table.set_rows(rows)

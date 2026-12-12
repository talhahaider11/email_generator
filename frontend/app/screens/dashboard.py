"""Main dashboard screen."""

from PySide6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.components.data_table import DataTable
from app.components.metric_card import MetricCard
from app.components.page_header import PageHeader


class DashboardScreen(QWidget):
    def __init__(self, api_client) -> None:
        super().__init__()
        self.api_client = api_client
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 24)

        layout.addWidget(PageHeader("Dashboard", "Provisioning overview and recent system activity"))

        cards = QGridLayout()
        cards.setSpacing(12)
        self.total = MetricCard("Total Accounts", "0", "Provisioned in database")
        self.success = MetricCard("Successful", "0", "Confirmed by provider")
        self.failed = MetricCard("Failed", "0", "Requires review")
        self.pending = MetricCard("Pending", "0", "Awaiting provisioning")
        self.distribution = MetricCard("Distribution", "0 / 0 / 0", "Pending / Success / Failed")
        cards.addWidget(self.total, 0, 0)
        cards.addWidget(self.success, 0, 1)
        cards.addWidget(self.failed, 0, 2)
        cards.addWidget(self.pending, 0, 3)
        cards.addWidget(self.distribution, 1, 0, 1, 4)
        layout.addLayout(cards)

        heading_row = QHBoxLayout()
        heading = QLabel("Recent Activity")
        heading.setStyleSheet("font-size: 14pt; font-weight: 650")
        heading_row.addWidget(heading)
        heading_row.addStretch()
        refresh = QPushButton("Refresh")
        refresh.clicked.connect(self.refresh)
        heading_row.addWidget(refresh)
        layout.addLayout(heading_row)

        self.activity = DataTable(
            ["Time", "Status", "Account", "Provider", "Message"]
        )
        layout.addWidget(self.activity)

    def refresh(self) -> None:
        status_code, payload = self.api_client.request("GET", "/api/v1/dashboard")
        if status_code != 200:
            self.total.set_value("!")
            self.success.set_value("!")
            self.failed.set_value("!")
            self.pending.set_value("!")
            self.activity.set_rows([])
            return
        self.total.set_value(str(payload.get("total_accounts", 0)))
        self.success.set_value(str(payload.get("successful_accounts", 0)))
        self.failed.set_value(str(payload.get("failed_accounts", 0)))
        self.pending.set_value(str(payload.get("pending_accounts", 0)))
        distribution = payload.get("distribution") or {}
        self.distribution.set_value(
            f"{distribution.get('pending', 0)} / "
            f"{distribution.get('succeeded', 0)} / "
            f"{distribution.get('failed', 0)}"
        )

        status_code, activity = self.api_client.request(
            "GET",
            "/api/v1/audit",
            params={"limit": 25},
        )
        if status_code != 200:
            self.activity.set_rows([])
            return
        self.activity.set_rows(
            [
                [
                    item.get("created_at", ""),
                    "Audit",
                    f"{item.get('entity_type', '')}:{item.get('entity_id', '')}",
                    item.get("actor_type", ""),
                    f"{item.get('action', '')} {item.get('details') or ''}",
                ]
                for item in activity
            ]
        )

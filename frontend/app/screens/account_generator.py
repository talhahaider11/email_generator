"""American identity and account generation screen."""

from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QProgressBar,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)
from PySide6.QtCore import QTimer

from app.components.data_table import DataTable
from app.components.page_header import PageHeader
from app.dialogs.confirm import notify


class AccountGeneratorScreen(QWidget):
    def __init__(self, api_client, provisioning: bool = False) -> None:
        super().__init__()
        self.api_client = api_client
        self.provisioning = provisioning
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 24)
        title = "Batch Provisioning" if provisioning else "American Name Generator"
        subtitle = (
            "Prepare authorized batch identities and review generated usernames"
            if provisioning
            else "Generate and manually edit synthetic American-style identities"
        )
        layout.addWidget(PageHeader(title, subtitle))

        form_card = QFrame()
        form_card.setObjectName("Card")
        form_layout = QVBoxLayout(form_card)
        form_layout.setContentsMargins(18, 16, 18, 16)

        fields = QFormLayout()
        self.first_name = QLineEdit()
        self.first_name.setPlaceholderText("Optional fixed first name")
        self.last_name = QLineEdit()
        self.last_name.setPlaceholderText("Optional fixed last name")
        self.domain = QLineEdit()
        self.domain.setPlaceholderText("Authorized domain, for example: example.com")
        self.provider = QComboBox()
        self.provider.addItem("No provider configured", None)
        self.initial_password = QLineEdit()
        self.initial_password.setPlaceholderText("Initial password for provider, if supported")
        self.initial_password.setEchoMode(QLineEdit.EchoMode.Password)
        self.count = QSpinBox()
        self.count.setRange(1, 1000)
        self.count.setValue(25)
        fields.addRow("First name", self.first_name)
        fields.addRow("Last name", self.last_name)
        fields.addRow("Authorized domain", self.domain)
        fields.addRow("Provider", self.provider)
        fields.addRow("Initial password", self.initial_password)
        fields.addRow("Count", self.count)
        form_layout.addLayout(fields)

        actions = QHBoxLayout()
        random_button = QPushButton("Generate Random")
        random_button.clicked.connect(self.generate_random)
        bulk_button = QPushButton("Generate Bulk")
        bulk_button.setObjectName("Primary")
        bulk_button.clicked.connect(self.generate_bulk)
        clear_button = QPushButton("Clear")
        clear_button.clicked.connect(self.clear)
        actions.addWidget(random_button)
        actions.addWidget(bulk_button)
        actions.addWidget(clear_button)
        provision_button = QPushButton("Provision Selected")
        provision_button.setObjectName("Danger")
        provision_button.clicked.connect(self.provision_selected)
        actions.addWidget(provision_button)
        batch_button = QPushButton("Start Batch Job")
        batch_button.setObjectName("Primary")
        batch_button.clicked.connect(self.start_batch_job)
        actions.addWidget(batch_button)
        pause_button = QPushButton("Pause")
        pause_button.clicked.connect(lambda: self.control_batch_job("pause"))
        resume_button = QPushButton("Resume")
        resume_button.clicked.connect(lambda: self.control_batch_job("resume"))
        cancel_button = QPushButton("Cancel")
        cancel_button.clicked.connect(lambda: self.control_batch_job("cancel"))
        retry_button = QPushButton("Retry")
        retry_button.clicked.connect(lambda: self.control_batch_job("retry"))
        actions.addWidget(pause_button)
        actions.addWidget(resume_button)
        actions.addWidget(cancel_button)
        actions.addWidget(retry_button)
        actions.addStretch()
        form_layout.addLayout(actions)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        form_layout.addWidget(self.progress)
        layout.addWidget(form_card)

        self.status = QLabel("")
        self.status.setObjectName("Subtitle")
        layout.addWidget(self.status)

        self.table = DataTable(
            ["First Name", "Last Name", "Display Name", "Username", "Email Address"]
        )
        layout.addWidget(self.table)
        self.refresh_providers()
        self.current_job_id: int | None = None

    def refresh_providers(self) -> None:
        status_code, payload = self.api_client.request("GET", "/api/v1/providers")
        if status_code != 200:
            return
        self.provider.clear()
        self.provider.addItem("No provider configured", None)
        for provider in payload:
            if provider.get("is_active"):
                self.provider.addItem(
                    f"{provider['display_name']} ({provider['provider_key']})",
                    provider["id"],
                )

    def set_status(self, message: str) -> None:
        self.status.setText(message)

    def generate_random(self) -> None:
        status_code, payload = self.api_client.request(
            "GET",
            "/api/v1/names/random",
        )
        if status_code != 200:
            notify(self, "Generation failed", self.api_client.error_message(status_code, payload), error=True)
            return
        self.table.set_rows(
            [[
                payload["first_name"],
                payload["last_name"],
                payload["display_name"],
                payload.get("username") or "",
                payload.get("email_address") or "",
            ]]
        )
        self.progress.setValue(100)
        self.set_status("One synthetic identity generated.")

    def generate_bulk(self) -> None:
        payload_request = {
            "count": self.count.value(),
            "first_name": self.first_name.text().strip() or None,
            "last_name": self.last_name.text().strip() or None,
            "domain": self.domain.text().strip() or None,
        }
        self.progress.setValue(10)
        status_code, payload = self.api_client.request(
            "POST",
            "/api/v1/names/generate",
            json=payload_request,
            timeout=30,
        )
        if status_code != 200:
            self.progress.setValue(0)
            notify(self, "Bulk generation failed", self.api_client.error_message(status_code, payload), error=True)
            return

        identities = payload.get("identities", [])
        rows = [
            [
                item["first_name"],
                item["last_name"],
                item["display_name"],
                item.get("username") or "",
                item.get("email_address") or "",
            ]
            for item in identities
        ]
        self.table.set_rows(rows)
        self.progress.setValue(100)
        self.set_status(f"{len(rows)} unique identities generated.")

    def clear(self) -> None:
        self.table.set_rows([])
        self.first_name.clear()
        self.last_name.clear()
        self.domain.clear()
        self.progress.setValue(0)
        self.set_status("")

    def provision_selected(self) -> None:
        row = self.table.currentRow()
        provider_id = self.provider.currentData()
        if row < 0:
            notify(self, "No identity selected", "Select a generated identity row first.")
            return
        if provider_id is None:
            notify(self, "Provider required", "Configure and select an authorized provider.")
            return
        if not self.initial_password.text():
            notify(self, "Password required", "Enter an initial password when the provider requires it.")
            return

        first_name = self.table.item(row, 0).text()
        last_name = self.table.item(row, 1).text()
        display_name = self.table.item(row, 2).text()
        email_address = self.table.item(row, 4).text()
        if not email_address:
            notify(self, "Domain required", "Generate a row with an authorized domain.")
            return

        status_code, payload = self.api_client.request(
            "POST",
            "/api/v1/providers/provision",
            json={
                "provider_id": provider_id,
                "email_address": email_address,
                "first_name": first_name,
                "last_name": last_name,
                "display_name": display_name,
                "initial_password": self.initial_password.text(),
            },
            timeout=60,
        )
        if status_code != 200:
            notify(self, "Provisioning failed", self.api_client.error_message(status_code, payload), error=True)
            return
        if not payload.get("provider_confirmed"):
            notify(self, "Unconfirmed provisioning", "The provider did not confirm account creation.", error=True)
            return
        self.set_status(
            f"Confirmed by provider: {email_address} ({payload['external_account_id']})"
        )
        warnings = payload.get("warnings") or []
        if warnings:
            notify(
                self,
                "Account created with provider warnings",
                f"The provider confirmed {email_address}, but follow-up configuration "
                f"needs attention:\n\n" + "\n".join(warnings),
            )

    def start_batch_job(self) -> None:
        provider_id = self.provider.currentData()
        if provider_id is None:
            notify(self, "Provider required", "Select an authorized provider.")
            return
        if not self.domain.text().strip():
            notify(self, "Domain required", "Enter an authorized domain.")
            return
        if not self.initial_password.text():
            notify(self, "Password required", "Enter the configured initial password.")
            return
        identities = []
        for row in range(self.table.rowCount()):
            if row >= self.count.value():
                break
            identities.append(
                {
                    "first_name": self.table.item(row, 0).text(),
                    "last_name": self.table.item(row, 1).text(),
                    "display_name": self.table.item(row, 2).text(),
                }
            )
        if len(identities) != self.count.value():
            notify(self, "Generate identities", "Generate the full identity batch before starting.")
            return

        status_code, payload = self.api_client.request(
            "POST",
            "/api/v1/provisioning/jobs",
            json={
                "provider_id": provider_id,
                "domain": self.domain.text().strip(),
                "count": self.count.value(),
                "initial_password": self.initial_password.text(),
                "batch_size": min(100, self.count.value()),
                "identities": identities,
            },
            timeout=30,
        )
        if status_code != 200:
            notify(self, "Batch start failed", self.api_client.error_message(status_code, payload), error=True)
            return
        self.current_job_id = payload["job_id"]
        self.set_status(f"Batch job {self.current_job_id} started.")
        self.progress.setValue(0)
        timer = getattr(self, "_batch_timer", None)
        if timer is None:
            timer = QTimer(self)
            timer.timeout.connect(self.poll_batch_job)
            self._batch_timer = timer
        timer.start(1000)

    def control_batch_job(self, action: str) -> None:
        if self.current_job_id is None:
            notify(self, "No batch job", "Start a batch job first.")
            return
        status_code, payload = self.api_client.request(
            "POST",
            f"/api/v1/provisioning/jobs/{self.current_job_id}/control",
            json={"action": action},
        )
        if status_code != 200:
            notify(self, "Job control failed", self.api_client.error_message(status_code, payload), error=True)
            return
        self.set_status(f"Batch job {action}: {payload['status']}")
        if action == "resume":
            timer = getattr(self, "_batch_timer", None)
            if timer:
                timer.start(1000)

    def poll_batch_job(self) -> None:
        if self.current_job_id is None:
            return
        status_code, payload = self.api_client.request(
            "GET",
            f"/api/v1/provisioning/jobs/{self.current_job_id}",
        )
        if status_code != 200:
            return
        total = payload["total_requested"] or 1
        processed = payload["processed_count"]
        self.progress.setValue(min(100, int(processed * 100 / total)))
        self.set_status(
            f"Job {payload['status']} — {processed}/{total}, "
            f"{payload['succeeded_count']} succeeded, "
            f"{payload['failed_count']} failed"
        )
        warning_logs = [
            log["message"]
            for log in payload.get("logs", [])
            if log.get("level") == "warning"
        ]
        if warning_logs:
            self.set_status(f"{self.status.text()}\nWarning: {warning_logs[0]}")
        if payload["status"] in ("completed", "failed", "cancelled"):
            timer = getattr(self, "_batch_timer", None)
            if timer:
                timer.stop()

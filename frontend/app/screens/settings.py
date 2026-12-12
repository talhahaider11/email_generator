"""Application settings screen."""

import json
from pathlib import Path

from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from app.components.page_header import PageHeader
from app.dialogs.confirm import notify
from app.styles.theme import apply_theme


class SettingsScreen(QWidget):
    def __init__(self, api_client) -> None:
        super().__init__()
        self.api_client = api_client
        self.settings_path = Path.home() / ".email-generator" / "frontend_settings.json"

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 24)
        layout.addWidget(PageHeader("Settings", "Configure backend connectivity and desktop appearance"))

        card = QFrame()
        card.setObjectName("Card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(18, 16, 18, 16)
        form = QFormLayout()

        self.api_url = QLineEdit()
        self.theme = QComboBox()
        self.theme.addItems(["Dark", "Light"])
        self.batch_size = QSpinBox()
        self.batch_size.setRange(1, 1000)
        self.batch_size.setValue(25)
        self.export_location = QLineEdit()

        form.addRow("API Base URL", self.api_url)
        form.addRow("Theme", self.theme)
        form.addRow("Default batch size", self.batch_size)
        form.addRow("Export location", self.export_location)
        card_layout.addLayout(form)

        actions = QHBoxLayout()
        test_connection = QPushButton("Test Connection")
        test_connection.clicked.connect(self.test_connection)
        save = QPushButton("Save Settings")
        save.setObjectName("Primary")
        save.clicked.connect(self.save_settings)
        backup = QPushButton("Create Database Backup")
        backup.clicked.connect(self.create_backup)
        restore = QPushButton("Restore Database")
        restore.setObjectName("Danger")
        restore.clicked.connect(self.restore_backup)
        actions.addWidget(test_connection)
        actions.addWidget(save)
        actions.addWidget(backup)
        actions.addWidget(restore)
        actions.addStretch()
        card_layout.addLayout(actions)
        layout.addWidget(card)
        layout.addStretch()

        self.load_settings()

    def load_settings(self) -> None:
        values = {}
        if self.settings_path.exists():
            try:
                values = json.loads(self.settings_path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                values = {}
        self.api_url.setText(values.get("api_url", self.api_client.base_url))
        self.theme.setCurrentText(values.get("theme", "Dark").title())
        self.batch_size.setValue(int(values.get("batch_size", 25)))
        self.export_location.setText(values.get("export_location", str(Path.home() / "EmailGeneratorExports")))

    def save_settings(self) -> None:
        if not self.api_url.text().strip().startswith(("http://", "https://")):
            notify(self, "Invalid API URL", "API Base URL must start with http:// or https://", error=True)
            return
        values = {
            "api_url": self.api_url.text().strip().rstrip("/"),
            "theme": self.theme.currentText(),
            "batch_size": self.batch_size.value(),
            "export_location": self.export_location.text().strip(),
        }
        try:
            self.settings_path.parent.mkdir(parents=True, exist_ok=True)
            self.settings_path.write_text(json.dumps(values, indent=2), encoding="utf-8")
            export_path = Path(values["export_location"])
            export_path.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            notify(self, "Settings not saved", str(exc), error=True)
            return

        self.api_client.set_base_url(values["api_url"])
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance()
        apply_theme(app, values["theme"].lower())
        notify(self, "Settings saved", "Frontend settings saved successfully.")

    def test_connection(self) -> None:
        url = self.api_url.text().strip()
        if not url.startswith(("http://", "https://")):
            notify(self, "Invalid API URL", "Enter a valid http:// or https:// backend URL.", error=True)
            return
        self.api_client.set_base_url(url)
        status_code, payload = self.api_client.request("GET", "/health")
        if status_code == 200:
            notify(self, "Connection successful", f"Backend is reachable: {payload}")
        else:
            notify(self, "Connection failed", self.api_client.error_message(status_code, payload), error=True)

    def create_backup(self) -> None:
        status_code, payload = self.api_client.request(
            "POST",
            "/api/v1/security/backup",
        )
        if status_code != 200:
            notify(self, "Backup failed", self.api_client.error_message(status_code, payload), error=True)
            return
        notify(
            self,
            "Backup created",
            f"{payload.get('backup_file')} was created securely.",
        )

    def restore_backup(self) -> None:
        from PySide6.QtWidgets import QFileDialog
        from app.dialogs.confirm import confirm

        if not confirm(
            self,
            "Restore database",
            "This replaces the active SQLite database. A pre-restore copy is created automatically.",
        ):
            return
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select SQLite backup",
            "",
            "SQLite database (*.db)",
        )
        if not file_path:
            return
        try:
            import httpx
            headers = {}
            if self.api_client.access_token:
                headers["Authorization"] = f"Bearer {self.api_client.access_token}"
            with open(file_path, "rb") as backup_file:
                response = httpx.post(
                    f"{self.api_client.base_url}/api/v1/security/restore",
                    headers=headers,
                    files={"file": (Path(file_path).name, backup_file, "application/octet-stream")},
                    timeout=60,
                )
        except (OSError, httpx.RequestError) as exc:
            notify(self, "Restore failed", str(exc), error=True)
            return
        if response.status_code != 200:
            try:
                payload = response.json()
                message = self.api_client.error_message(response.status_code, payload)
            except ValueError:
                message = f"Restore failed (HTTP {response.status_code})."
            notify(self, "Restore failed", message, error=True)
            return
        notify(self, "Restore complete", "The database backup was validated and restored.")

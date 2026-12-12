"""Customer management screen."""

from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QCheckBox,
    QInputDialog,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.components.data_table import DataTable
from app.components.page_header import PageHeader
from app.dialogs.confirm import notify


class CustomersScreen(QWidget):
    def __init__(self, api_client) -> None:
        super().__init__()
        self.api_client = api_client
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 24)
        layout.addWidget(PageHeader("Customers", "Manage customer records and account ownership"))

        toolbar = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search customer")
        self.search.textChanged.connect(self.filter_rows)
        refresh = QPushButton("Refresh")
        refresh.clicked.connect(self.refresh)
        add = QPushButton("Register Customer")
        add.setObjectName("Primary")
        add.clicked.connect(self.register_customer)
        assign = QPushButton("Assign Account")
        assign.clicked.connect(self.assign_account)
        delivery = QPushButton("Prepare Delivery")
        delivery.clicked.connect(self.prepare_delivery)
        toolbar.addWidget(self.search)
        toolbar.addStretch()
        toolbar.addWidget(refresh)
        toolbar.addWidget(add)
        toolbar.addWidget(assign)
        toolbar.addWidget(delivery)
        layout.addLayout(toolbar)

        self.table = DataTable(
            ["Customer ID", "Full Name", "Email", "Phone", "Active", "Created"]
        )
        layout.addWidget(self.table)
        self.rows: list[list[str]] = []

    def refresh(self) -> None:
        status_code, payload = self.api_client.request(
            "GET",
            "/api/v1/customers",
            params={"search": self.search.text().strip() or None},
        )
        if status_code != 200:
            notify(self, "Refresh failed", self.api_client.error_message(status_code, payload), error=True)
            return
        items = payload if isinstance(payload, list) else payload.get("items", [])
        self.rows = [
            [
                str(item.get("customer_number", "")),
                item.get("full_name", ""),
                item.get("email", ""),
                item.get("phone", ""),
                "Yes" if item.get("is_active") else "No",
                item.get("created_at", ""),
            ]
            for item in items
        ]
        self.filter_rows()

    def filter_rows(self) -> None:
        query = self.search.text().strip().casefold()
        self.table.set_rows(
            [row for row in self.rows if not query or query in " ".join(row).casefold()]
        )

    def register_customer(self) -> None:
        dialog = QDialog(self)
        dialog.setWindowTitle("Register Customer")
        dialog.resize(430, 330)
        layout = QVBoxLayout(dialog)
        form = QFormLayout()
        customer_number = QLineEdit()
        customer_number.setPlaceholderText("CUST-0001")
        full_name = QLineEdit()
        email = QLineEdit()
        email.setPlaceholderText("customer@example.com")
        phone = QLineEdit()
        initial_password = QLineEdit()
        initial_password.setEchoMode(QLineEdit.EchoMode.Password)
        initial_password.setPlaceholderText("Optional common or customer password")
        active = QCheckBox("Active")
        active.setChecked(True)
        form.addRow("Customer ID", customer_number)
        form.addRow("Full name", full_name)
        form.addRow("Email", email)
        form.addRow("Phone", phone)
        form.addRow("Initial password", initial_password)
        form.addRow("", active)
        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        payload_request = {
            "customer_number": customer_number.text().strip(),
            "full_name": full_name.text().strip(),
            "email": email.text().strip(),
            "phone": phone.text().strip() or None,
            "is_active": active.isChecked(),
            "initial_password": initial_password.text() or None,
        }
        status_code, payload = self.api_client.request(
            "POST",
            "/api/v1/customers",
            json=payload_request,
        )
        if status_code not in (200, 201):
            notify(self, "Registration failed", self.api_client.error_message(status_code, payload), error=True)
            return
        notify(self, "Customer registered", f"{payload['full_name']} was registered successfully.")
        self.refresh()

    def assign_account(self) -> None:
        row = self.table.currentRow()
        if row < 0:
            notify(self, "Customer required", "Select a customer row first.")
            return
        customer_number = self.table.item(row, 0).text()
        account_id, accepted = QInputDialog.getInt(
            self,
            "Assign account",
            f"Email account ID for {customer_number}:",
            1,
            1,
            2147483647,
        )
        if not accepted:
            return
        status_code, customers = self.api_client.request(
            "GET",
            "/api/v1/customers",
            params={"search": customer_number},
        )
        if status_code != 200:
            notify(self, "Assignment failed", self.api_client.error_message(status_code, customers), error=True)
            return
        customer = next(
            (item for item in customers if item.get("customer_number") == customer_number),
            None,
        )
        if customer is None:
            notify(self, "Assignment failed", "Customer was not found.")
            return
        status_code, payload = self.api_client.request(
            "POST",
            "/api/v1/customers/assignments",
            json={"customer_id": customer["id"], "account_id": account_id},
        )
        if status_code not in (200, 201):
            notify(self, "Assignment failed", self.api_client.error_message(status_code, payload), error=True)
            return
        notify(self, "Account assigned", "The account is now owned by the selected customer.")

    def prepare_delivery(self) -> None:
        row = self.table.currentRow()
        if row < 0:
            notify(self, "Customer required", "Select a customer row first.")
            return
        customer_number = self.table.item(row, 0).text()
        account_id, accepted = QInputDialog.getInt(
            self,
            "Prepare credential delivery",
            f"Email account ID for {customer_number}:",
            1,
            1,
            2147483647,
        )
        if not accepted:
            return
        password, accepted = QInputDialog.getText(
            self,
            "Initial password",
            "Initial password (encrypted in the backend):",
            QLineEdit.EchoMode.Password,
        )
        if not accepted:
            return
        status_code, customers = self.api_client.request(
            "GET",
            "/api/v1/customers",
            params={"search": customer_number},
        )
        if status_code != 200:
            notify(self, "Delivery failed", self.api_client.error_message(status_code, customers), error=True)
            return
        customer = next(
            (item for item in customers if item.get("customer_number") == customer_number),
            None,
        )
        if customer is None:
            notify(self, "Delivery failed", "Customer was not found.")
            return
        status_code, payload = self.api_client.request(
            "POST",
            "/api/v1/customers/deliveries",
            json={
                "customer_id": customer["id"],
                "account_id": account_id,
                "delivery_method": "encrypted_email",
                "initial_password": password or None,
            },
        )
        if status_code not in (200, 201):
            notify(self, "Delivery failed", self.api_client.error_message(status_code, payload), error=True)
            return
        notify(
            self,
            "Delivery prepared",
            "Password was encrypted and plaintext was omitted from logs and API response.",
        )

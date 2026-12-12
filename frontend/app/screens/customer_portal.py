from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from app.components.data_table import DataTable
from app.components.page_header import PageHeader
from app.dialogs.confirm import notify


class CustomerPortalScreen(QWidget):
    def __init__(self, api_client) -> None:
        super().__init__()
        self.api_client = api_client
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 24)
        layout.addWidget(PageHeader("Customer Portal", "Secure customer login, assigned accounts and support"))

        login_row = QHBoxLayout()
        self.email = QLineEdit()
        self.email.setPlaceholderText("Customer email")
        self.password = QLineEdit()
        self.password.setPlaceholderText("Customer password")
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        login = QPushButton("Customer Sign In")
        login.setObjectName("Primary")
        login.clicked.connect(self.login)
        login_row.addWidget(self.email)
        login_row.addWidget(self.password)
        login_row.addWidget(login)
        layout.addLayout(login_row)

        self.accounts = DataTable(
            ["Email Address", "Provider", "Provisioning", "Activation", "Created"]
        )
        layout.addWidget(self.accounts)

        support_row = QHBoxLayout()
        self.support_subject = QLineEdit()
        self.support_subject.setPlaceholderText("Support subject")
        submit_support = QPushButton("Submit Support Request")
        submit_support.clicked.connect(self.submit_support)
        support_row.addWidget(self.support_subject)
        support_row.addWidget(submit_support)
        layout.addLayout(support_row)
        self.support_message = QTextEdit()
        self.support_message.setPlaceholderText("Describe the support request")
        self.support_message.setMaximumHeight(120)
        layout.addWidget(self.support_message)

    def login(self) -> None:
        email = self.email.text().strip()
        password = self.password.text()
        if not email or len(password) < 8:
            notify(self, "Login required", "Enter a valid customer email and password.", error=True)
            return
        status_code, payload = self.api_client.request(
            "POST",
            "/api/v1/customers/portal/login",
            json={"email": email, "password": password},
        )
        if status_code != 200:
            notify(self, "Customer login failed", self.api_client.error_message(status_code, payload), error=True)
            return
        self.api_client.set_access_token(payload["access_token"])
        me_status, me = self.api_client.request("GET", "/api/v1/customers/portal/me")
        if me_status != 200:
            notify(self, "Customer profile failed", self.api_client.error_message(me_status, me), error=True)
            return
        accounts_status, accounts = self.api_client.request(
            "GET",
            "/api/v1/customers/portal/accounts",
        )
        if accounts_status != 200:
            notify(self, "Account access failed", self.api_client.error_message(accounts_status, accounts), error=True)
            return
        self.accounts.set_rows(
            [
                [
                    item["email_address"],
                    item["provider"],
                    item["provisioning_status"],
                    item["activation_status"],
                    item["created_at"],
                ]
                for item in accounts
            ]
        )
        notify(self, "Customer signed in", f"Signed in as {me['full_name']}.")

    def submit_support(self) -> None:
        subject = self.support_subject.text().strip()
        message = self.support_message.toPlainText().strip()
        if len(subject) < 3 or len(message) < 3:
            notify(self, "Support request incomplete", "Add a subject and support message.")
            return
        status_code, payload = self.api_client.request(
            "POST",
            "/api/v1/customers/portal/support",
            json={"subject": subject, "message": message},
        )
        if status_code != 200:
            notify(self, "Support request failed", self.api_client.error_message(status_code, payload), error=True)
            return
        self.support_subject.clear()
        self.support_message.clear()
        notify(self, "Support request submitted", "The support ticket is now open.")

"""Admin login screen."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.api.auth import login
from app.dialogs.confirm import notify


class LoginScreen(QWidget):
    def __init__(self, api_client, open_application) -> None:
        super().__init__()
        self.api_client = api_client
        self.open_application = open_application
        self.setWindowTitle("Email Generator - Administrator Login")
        self.resize(420, 520)

        root = QHBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        card = QFrame()
        card.setObjectName("Card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(34, 36, 34, 36)
        card_layout.setSpacing(12)

        title = QLabel("Welcome back")
        title.setObjectName("Title")
        subtitle = QLabel("Sign in to the provisioning workspace")
        subtitle.setObjectName("Subtitle")

        self.username = QLineEdit()
        self.username.setPlaceholderText("Administrator username")
        self.password = QLineEdit()
        self.password.setPlaceholderText("Password")
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.status = QLabel("")
        self.status.setObjectName("Subtitle")
        self.status.setAlignment(Qt.AlignmentFlag.AlignCenter)

        sign_in = QPushButton("Sign in")
        sign_in.setObjectName("Primary")
        sign_in.clicked.connect(self.sign_in)
        self.password.returnPressed.connect(self.sign_in)

        card_layout.addWidget(title)
        card_layout.addWidget(subtitle)
        card_layout.addSpacing(18)
        card_layout.addWidget(QLabel("Username"))
        card_layout.addWidget(self.username)
        card_layout.addWidget(QLabel("Password"))
        card_layout.addWidget(self.password)
        card_layout.addSpacing(10)
        card_layout.addWidget(sign_in)
        card_layout.addWidget(self.status)
        card_layout.addStretch()
        root.addWidget(card)

    def sign_in(self) -> None:
        username = self.username.text().strip()
        password = self.password.text()
        if len(username) < 3:
            self.status.setText("Enter a valid administrator username.")
            return
        if len(password) < 8:
            self.status.setText("Enter a valid password.")
            return

        self.status.setText("Signing in...")
        QApplication.processEvents()
        status_code, token, error = login(self.api_client, username, password)
        if status_code != 200 or token is None:
            self.status.setText(error)
            notify(self, "Authentication failed", error, error=True)
            return

        status_code, payload = self.api_client.get_current_user()
        if status_code != 200:
            self.status.setText(self.api_client.error_message(status_code, payload))
            return
        self.close()
        self.open_application()

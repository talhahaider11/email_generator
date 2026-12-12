from PySide6.QtWidgets import QLabel, QPushButton, QVBoxLayout, QWidget


class Sidebar(QWidget):
    def __init__(self, navigate_callback) -> None:
        super().__init__()
        self.setObjectName("Sidebar")
        self.setFixedWidth(225)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 18, 14, 14)
        layout.setSpacing(6)

        brand = QLabel("EMAIL CONTROL")
        brand.setStyleSheet("font-size: 14pt; font-weight: 700; letter-spacing: 1px;")
        layout.addWidget(brand)
        layout.addSpacing(16)

        self.buttons: dict[str, QPushButton] = {}
        items = [
            ("Dashboard", "dashboard"),
            ("Name Generator", "names"),
            ("Provisioning", "provisioning"),
            ("Accounts", "accounts"),
            ("Customers", "customers"),
            ("Customer Portal", "customer_portal"),
            ("Reports", "reports"),
            ("Activity Logs", "logs"),
            ("Settings", "settings"),
            ("Administrators", "admins"),
        ]
        for label, key in items:
            button = QPushButton(label)
            button.setObjectName("Nav")
            button.clicked.connect(lambda checked=False, page=key: navigate_callback(page))
            layout.addWidget(button)
            self.buttons[key] = button

        layout.addStretch()

    def set_active(self, key: str) -> None:
        for page_key, button in self.buttons.items():
            button.setObjectName("NavActive" if page_key == key else "Nav")
            button.style().unpolish(button)
            button.style().polish(button)

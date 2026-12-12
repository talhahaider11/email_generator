from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app.navigation.sidebar import Sidebar
from app.screens.account_generator import AccountGeneratorScreen
from app.screens.accounts import AccountsScreen
from app.screens.customers import CustomersScreen
from app.screens.dashboard import DashboardScreen
from app.screens.reports import ReportsScreen
from app.screens.settings import SettingsScreen
from app.screens.activity_logs import ActivityLogsScreen
from app.screens.customer_portal import CustomerPortalScreen
from app.dialogs.confirm import confirm
from app.screens.admins import AdminsScreen


class MainWindow(QMainWindow):
    def __init__(self, api_client) -> None:
        super().__init__()
        self.api_client = api_client
        self.setWindowTitle("Email Generator - Administration")
        self.resize(1280, 820)
        self.setMinimumSize(980, 620)

        root = QWidget()
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        self.sidebar = Sidebar(self.navigate)
        root_layout.addWidget(self.sidebar)

        content = QWidget()
        content.setObjectName("Content")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)

        header = QWidget()
        header.setObjectName("Header")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(20, 10, 20, 10)
        self.header_title = QLabel("Dashboard")
        self.header_title.setStyleSheet("font-size: 12pt; font-weight: 600")
        header_layout.addWidget(self.header_title)
        header_layout.addStretch()
        self.user_label = QLabel("")
        header_layout.addWidget(self.user_label)
        logout = QPushButton("Sign out")
        logout.clicked.connect(self.sign_out)
        header_layout.addWidget(logout)
        content_layout.addWidget(header)

        self.stack = QStackedWidget()
        self.pages = {
            "dashboard": DashboardScreen(api_client),
            "names": AccountGeneratorScreen(api_client),
            "provisioning": AccountGeneratorScreen(api_client, provisioning=True),
            "accounts": AccountsScreen(api_client),
            "customers": CustomersScreen(api_client),
            "customer_portal": CustomerPortalScreen(api_client),
            "reports": ReportsScreen(api_client),
            "logs": ActivityLogsScreen(api_client),
            "settings": SettingsScreen(api_client),
            "admins": AdminsScreen(api_client),
        }
        for page in self.pages.values():
            self.stack.addWidget(page)
        content_layout.addWidget(self.stack)
        root_layout.addWidget(content)
        self.setCentralWidget(root)

        self.navigate("dashboard")
        self.load_current_user()

    def load_current_user(self) -> None:
        status_code, payload = self.api_client.get_current_user()
        if status_code == 200 and isinstance(payload, dict):
            name = payload.get("full_name") or payload.get("username") or "Administrator"
            self.user_label.setText(name)

    def navigate(self, key: str) -> None:
        page = self.pages.get(key)
        if page is None:
            return
        self.stack.setCurrentWidget(page)
        if hasattr(page, "refresh"):
            page.refresh()
        self.sidebar.set_active(key)
        labels = {
            "dashboard": "Dashboard",
            "names": "American Name Generator",
            "provisioning": "Email Provisioning",
            "accounts": "Account List",
            "customers": "Customer Management",
            "customer_portal": "Customer Portal",
            "reports": "Reports",
            "logs": "Activity Logs",
            "settings": "Settings",
            "admins": "Administrators",
        }
        self.header_title.setText(labels[key])

    def sign_out(self) -> None:
        if not confirm(self, "Sign out", "Sign out of the administration workspace?"):
            return
        self.api_client.request("POST", "/api/v1/auth/logout")
        self.api_client.set_access_token(None)
        self.close()

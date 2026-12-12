import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from app.api.client import ApiClient
from app.navigation.main_window import MainWindow
from app.screens.account_generator import AccountGeneratorScreen
from app.screens.login import LoginScreen


app = QApplication.instance() or QApplication([])


def test_login_screen_builds():
    screen = LoginScreen(ApiClient(), lambda: None)
    assert screen.windowTitle()
    assert screen.username.placeholderText()
    assert screen.password.echoMode()


def test_name_screen_builds():
    screen = AccountGeneratorScreen(ApiClient())
    assert screen.count.value() == 25
    assert screen.table.columnCount() == 5


def test_main_window_has_required_screens():
    window = MainWindow(ApiClient())
    assert window.stack.count() == 10
    assert set(window.pages) == {
        "dashboard",
        "names",
        "provisioning",
        "accounts",
        "customers",
        "customer_portal",
        "admins",
        "reports",
        "logs",
        "settings",
    }

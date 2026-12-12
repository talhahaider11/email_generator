"""Frontend startup coordinator."""

import sys

from PySide6.QtWidgets import QApplication

from app.api.client import ApiClient
from app.navigation.main_window import MainWindow
from app.screens.login import LoginScreen
from app.styles.theme import apply_theme


def run() -> None:
    app = QApplication(sys.argv)
    app.setApplicationName("Email Generator")
    app.setOrganizationName("EmailGenerator")

    api_client = ApiClient()
    apply_theme(app, "dark")

    def open_application() -> None:
        window = MainWindow(api_client)
        window.show()
        app._main_window = window

    login = LoginScreen(api_client, open_application)
    login.show()
    app._login_window = login
    sys.exit(app.exec())

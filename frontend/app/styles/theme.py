"""Qt style sheets for dark and light themes."""

from PySide6.QtWidgets import QApplication


DARK = """
QWidget { background: #0f172a; color: #e5e7eb; font-family: Segoe UI; font-size: 10pt; }
QWidget#Sidebar { background: #111827; border-right: 1px solid #1f2937; }
QWidget#Header { background: #111827; border-bottom: 1px solid #1f2937; }
QWidget#Content { background: #0f172a; }
QFrame#Card { background: #111827; border: 1px solid #1f2937; border-radius: 12px; }
QLabel#Title { color: #f8fafc; font-size: 22pt; font-weight: 700; }
QLabel#Subtitle { color: #94a3b8; }
QLabel#Metric { color: #f8fafc; font-size: 20pt; font-weight: 700; }
QPushButton { background: #1f2937; border: 1px solid #374151; border-radius: 8px; padding: 8px 14px; }
QPushButton:hover { background: #374151; }
QPushButton:pressed { background: #4b5563; }
QPushButton#Primary { background: #2563eb; border: 1px solid #3b82f6; color: white; font-weight: 600; }
QPushButton#Primary:hover { background: #1d4ed8; }
QPushButton#Danger { background: #991b1b; border: 1px solid #b91c1c; color: white; }
QPushButton#Nav { text-align: left; border: none; border-radius: 8px; padding: 10px 12px; color: #cbd5e1; }
QPushButton#Nav:hover { background: #1f2937; color: white; }
QPushButton#NavActive { text-align: left; border: none; border-radius: 8px; padding: 10px 12px; background: #1d4ed8; color: white; }
QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QSpinBox { background: #0b1220; border: 1px solid #334155; border-radius: 7px; padding: 7px; selection-background-color: #2563eb; }
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QComboBox:focus, QSpinBox:focus { border: 1px solid #60a5fa; }
QComboBox::drop-down { border: none; width: 24px; }
QTableWidget, QTableView { background: #111827; alternate-background-color: #151f31; gridline-color: #263244; border: 1px solid #263244; border-radius: 8px; }
QHeaderView::section { background: #1f2937; color: #dbeafe; border: none; border-right: 1px solid #374151; border-bottom: 1px solid #374151; padding: 8px; }
QProgressBar { background: #1f2937; border: 1px solid #374151; border-radius: 7px; text-align: center; }
QProgressBar::chunk { background: #2563eb; border-radius: 6px; }
QToolTip { background: #1f2937; color: #f8fafc; border: 1px solid #475569; }
"""


LIGHT = """
QWidget { background: #f8fafc; color: #0f172a; font-family: Segoe UI; font-size: 10pt; }
QWidget#Sidebar { background: #ffffff; border-right: 1px solid #e2e8f0; }
QWidget#Header { background: #ffffff; border-bottom: 1px solid #e2e8f0; }
QWidget#Content { background: #f8fafc; }
QFrame#Card { background: #ffffff; border: 1px solid #e2e8f0; border-radius: 12px; }
QLabel#Title { color: #0f172a; font-size: 22pt; font-weight: 700; }
QLabel#Subtitle { color: #64748b; }
QLabel#Metric { color: #0f172a; font-size: 20pt; font-weight: 700; }
QPushButton { background: #ffffff; border: 1px solid #cbd5e1; border-radius: 8px; padding: 8px 14px; }
QPushButton:hover { background: #f1f5f9; }
QPushButton#Primary { background: #2563eb; border: 1px solid #2563eb; color: white; font-weight: 600; }
QPushButton#Primary:hover { background: #1d4ed8; }
QPushButton#Danger { background: #dc2626; border: 1px solid #dc2626; color: white; }
QPushButton#Nav { text-align: left; border: none; border-radius: 8px; padding: 10px 12px; color: #334155; }
QPushButton#Nav:hover { background: #e2e8f0; }
QPushButton#NavActive { text-align: left; border: none; border-radius: 8px; padding: 10px 12px; background: #2563eb; color: white; }
QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QSpinBox { background: white; border: 1px solid #cbd5e1; border-radius: 7px; padding: 7px; }
QTableWidget, QTableView { background: white; alternate-background-color: #f8fafc; gridline-color: #e2e8f0; border: 1px solid #e2e8f0; border-radius: 8px; }
QHeaderView::section { background: #f1f5f9; color: #334155; border: none; border-right: 1px solid #e2e8f0; border-bottom: 1px solid #e2e8f0; padding: 8px; }
QProgressBar { background: #e2e8f0; border: 1px solid #cbd5e1; border-radius: 7px; text-align: center; }
QProgressBar::chunk { background: #2563eb; border-radius: 6px; }
"""


def apply_theme(app: QApplication, theme: str) -> None:
    app.setStyleSheet(DARK if theme == "dark" else LIGHT)

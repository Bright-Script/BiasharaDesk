"""Sidebar and pages. Only finished sections are listed."""
from PySide6.QtWidgets import (QHBoxLayout, QListWidget, QMainWindow,
                               QStackedWidget, QWidget)

from app.services.auth import PERMISSIONS
from app.ui.backup import BackupPage
from app.ui.dashboard import DashboardPage
from app.ui.expenses import ExpensesPage
from app.ui.history import HistoryPage
from app.ui.inventory import InventoryPage
from app.ui.pos import PosPage
from app.ui.products import ProductsPage
from app.ui.reports import ReportsPage
from app.ui.settings import SettingsPage

STYLE = """
QMainWindow, QDialog, QScrollArea { background: #f4f6f8; }
QWidget { color: #1f2933; font-size: 14px; }
QListWidget { background: white; border: 1px solid #dde3e8; border-radius: 6px; }
QListWidget#sidebar { background: #14342b; color: white; border: 0; border-radius: 0;
                      font-size: 15px; }
QListWidget#sidebar::item { padding: 14px; }
QListWidget#sidebar::item:selected { background: #1f7a5c; color: white; }
QPushButton { background: #1f7a5c; color: white; border: 0;
              border-radius: 6px; padding: 9px 16px; }
QPushButton:hover { background: #17624a; }
QPushButton:disabled { background: #a7b4af; }
QLineEdit, QComboBox, QDateEdit { background: white; border: 1px solid #cbd2d9;
                                  border-radius: 6px; padding: 7px; }
QTableWidget { background: white; border: 1px solid #dde3e8; border-radius: 6px; }
QHeaderView::section { background: #e9eef1; border: 0; padding: 8px; font-weight: bold; }
QFrame#card { background: white; border-radius: 8px; }
QLabel#cardTitle { color: #616e7c; font-weight: bold; }
QLabel#cardValue { font-size: 22px; font-weight: bold; }
QLabel#heading { font-size: 24px; font-weight: bold; }
"""


class MainWindow(QMainWindow):
    def __init__(self, sessions, user) -> None:
        super().__init__()
        self.setWindowTitle(f"BiasharaDesk – {user.username} ({user.role})")
        self.resize(1200, 760)
        sidebar, pages = QListWidget(), QStackedWidget()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(190)
        if "view_reports" in PERMISSIONS[user.role]:
            sidebar.addItem("Dashboard")
            dashboard = DashboardPage(sessions, user)
            pages.addWidget(dashboard)
            pages.currentChanged.connect(
                lambda _: pages.currentWidget() is dashboard and dashboard.refresh())
        if "sell" in PERMISSIONS[user.role]:
            sidebar.addItem("Point of Sale")
            pages.addWidget(PosPage(sessions, user))
        sidebar.addItem("Sales History")
        history = HistoryPage(sessions, user)
        pages.addWidget(history)
        pages.currentChanged.connect(lambda _: history.refresh())
        sidebar.addItem("Products")
        products = ProductsPage(sessions, user)
        pages.addWidget(products)
        pages.currentChanged.connect(lambda _: products.refresh())
        if "manage_inventory" in PERMISSIONS[user.role]:
            sidebar.addItem("Inventory")
            inventory = InventoryPage(sessions, user)
            pages.addWidget(inventory)
            pages.currentChanged.connect(lambda _: inventory.refresh())
        if "manage_expenses" in PERMISSIONS[user.role]:
            sidebar.addItem("Expenses")
            pages.addWidget(ExpensesPage(sessions, user))
        if "view_reports" in PERMISSIONS[user.role]:
            sidebar.addItem("Reports")
            reports = ReportsPage(sessions, user)
            pages.addWidget(reports)
            pages.currentChanged.connect(lambda _: reports.refresh())
        if "manage_backups" in PERMISSIONS[user.role]:
            sidebar.addItem("Backup")
            pages.addWidget(BackupPage(sessions))
        if "manage_users" in PERMISSIONS[user.role]:
            sidebar.addItem("Settings")
            pages.addWidget(SettingsPage(sessions, user))
        sidebar.currentRowChanged.connect(pages.setCurrentIndex)
        sidebar.setCurrentRow(0)
        body = QWidget()
        layout = QHBoxLayout(body)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(sidebar)
        layout.addWidget(pages)
        self.setCentralWidget(body)

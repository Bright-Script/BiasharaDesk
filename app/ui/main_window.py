"""Sidebar and pages. Only finished sections are listed."""
from PySide6.QtWidgets import (QHBoxLayout, QListWidget, QMainWindow,
                               QStackedWidget, QWidget)

from app.services.auth import PERMISSIONS
from app.ui.backup import BackupPage
from app.ui.expenses import ExpensesPage
from app.ui.inventory import InventoryPage
from app.ui.pos import PosPage
from app.ui.products import ProductsPage
from app.ui.reports import ReportsPage

STYLE = """
QListWidget { background: #14342b; color: white; border: 0; font-size: 15px; }
QListWidget::item { padding: 14px; }
QListWidget::item:selected { background: #1f7a5c; }
QPushButton { background: #1f7a5c; color: white; border: 0;
              border-radius: 4px; padding: 8px 16px; }
QLineEdit { padding: 7px; }
"""


class MainWindow(QMainWindow):
    def __init__(self, sessions, user) -> None:
        super().__init__()
        self.setWindowTitle(f"BiasharaDesk – {user.username} ({user.role})")
        self.resize(1000, 620)
        sidebar, pages = QListWidget(), QStackedWidget()
        sidebar.setFixedWidth(190)
        if "sell" in PERMISSIONS[user.role]:
            sidebar.addItem("Point of Sale")
            pages.addWidget(PosPage(sessions, user))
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
        sidebar.currentRowChanged.connect(pages.setCurrentIndex)
        sidebar.setCurrentRow(0)
        body = QWidget()
        layout = QHBoxLayout(body)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(sidebar)
        layout.addWidget(pages)
        self.setCentralWidget(body)

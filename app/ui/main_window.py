"""Main window: branded sidebar, theme switch and the pages each role may use."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (QApplication, QCheckBox, QHBoxLayout, QLabel,
                               QListWidget, QMainWindow, QScrollArea, QStackedWidget,
                               QVBoxLayout, QWidget)

from app.services.auth import PERMISSIONS
from app.ui import branding, theme
from app.ui.backup import BackupPage
from app.ui.dashboard import DashboardPage
from app.ui.expenses import ExpensesPage
from app.ui.history import HistoryPage
from app.ui.inventory import InventoryPage
from app.ui.pos import PosPage
from app.ui.products import ProductsPage
from app.ui.reports import ReportsPage
from app.ui.settings import SettingsPage
from app.version import __version__


class MainWindow(QMainWindow):
    def __init__(self, sessions, user, license_status=None) -> None:
        super().__init__()
        self.setWindowTitle(f"BiasharaDesk - {user.username} ({user.role})")
        self.resize(1200, 760)
        allowed = PERMISSIONS[user.role]
        self.folder = branding.data_folder(sessions)
        self.sidebar, self.pages = QListWidget(objectName="sidebar"), QStackedWidget()
        entries = (
            ("view_reports", "Dashboard", lambda: DashboardPage(sessions, user)),
            ("sell", "Point of Sale", lambda: PosPage(sessions, user)),
            (None, "Sales History", lambda: HistoryPage(sessions, user)),
            (None, "Products", lambda: ProductsPage(sessions, user)),
            ("manage_inventory", "Inventory", lambda: InventoryPage(sessions, user)),
            ("manage_expenses", "Expenses", lambda: ExpensesPage(sessions, user)),
            ("view_reports", "Reports", lambda: ReportsPage(sessions, user)),
            ("manage_users", "Settings", lambda: SettingsPage(sessions, user)),
            ("manage_backups", "Backup", lambda: BackupPage(sessions)),
        )
        for permission, title, build in entries:
            if permission is None or permission in allowed:
                self.sidebar.addItem(title)
                page = build()
                self.pages.addWidget(self.scrollable(page) if title == "Settings" else page)
                if title == "Settings":
                    page.logo_changed.connect(self.load_logo)
                    page.activation_changed.connect(self.update_license)
        self.sidebar.currentRowChanged.connect(self.show_page)

        self.logo = QLabel(alignment=Qt.AlignmentFlag.AlignCenter)
        self.logo.setFixedSize(44, 44)
        self.load_logo()
        brand = QHBoxLayout()
        brand.addWidget(self.logo)
        brand.addWidget(QLabel("BiasharaDesk", objectName="brand"), 1)
        self.dark_box = QCheckBox("Dark mode")
        self.dark_box.setChecked(bool(QApplication.instance().property("dark")))
        self.dark_box.toggled.connect(self.change_theme)
        side = QWidget(objectName="side")
        side.setFixedWidth(210)
        column = QVBoxLayout(side)
        column.setContentsMargins(8, 14, 8, 14)
        column.addLayout(brand)
        column.addWidget(self.sidebar, 1)
        column.addWidget(self.dark_box)
        version = QLabel(f"Version {__version__}")
        version.setStyleSheet("color: #9fb8ae; font-size: 12px;")
        column.addWidget(version)
        self.trial_label = QLabel()
        self.trial_label.setStyleSheet("color: #f2c94c; font-weight: bold;")
        column.addWidget(self.trial_label)
        self.update_license(license_status)

        body = QWidget()
        layout = QHBoxLayout(body)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(side)
        layout.addWidget(self.pages, 1)
        self.setCentralWidget(body)
        self.sidebar.setCurrentRow(0)

    @staticmethod
    def scrollable(page: QWidget) -> QScrollArea:
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setWidget(page)
        return area

    def update_license(self, status) -> None:
        """Show the days left on a trial, or when a subscription is close to ending."""
        text = ""
        if status and status.ok and status.days_left is not None:
            left = status.days_left
            if status.kind == "trial" or left <= 14:
                name = status.kind.capitalize()
                text = (f"{name} ends today" if left == 0
                        else f"{name}: {left} day{'s' * (left != 1)} left")
        self.trial_label.setText(text)
        self.trial_label.setVisible(bool(text))

    def load_logo(self) -> None:
        """Show the shop logo (or the default icon) in the sidebar and as the window icon."""
        pixmap = branding.logo_pixmap(self.folder)
        self.logo.setPixmap(pixmap.scaled(44, 44, Qt.AspectRatioMode.KeepAspectRatio,
                                          Qt.TransformationMode.SmoothTransformation))
        icon = QIcon(pixmap)
        self.setWindowIcon(icon)
        QApplication.setWindowIcon(icon)

    def show_page(self, row: int) -> None:
        self.pages.setCurrentIndex(row)
        refresh = getattr(self.pages.currentWidget(), "refresh", None)
        if refresh:
            refresh()

    def change_theme(self, dark: bool) -> None:
        theme.apply_theme(QApplication.instance(), dark)
        theme.save_dark(dark)
        self.show_page(self.sidebar.currentRow())  # redraw charts in the new colours

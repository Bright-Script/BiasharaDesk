"""Sidebar and pages. Only finished sections are listed."""
from PySide6.QtWidgets import (QHBoxLayout, QListWidget, QMainWindow,
                               QStackedWidget, QWidget)

from app.ui.products import ProductsPage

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
        sidebar.addItem("Products")
        pages.addWidget(ProductsPage(sessions, user))
        sidebar.currentRowChanged.connect(pages.setCurrentIndex)
        sidebar.setCurrentRow(0)
        body = QWidget()
        layout = QHBoxLayout(body)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(sidebar)
        layout.addWidget(pages)
        self.setCentralWidget(body)

"""Light and dark appearance, remembered for each Windows user."""
from PySide6.QtCore import QSettings, Qt
from PySide6.QtWidgets import QApplication

COLORS = {
    "light": {"bg": "#f4f6f8", "surface": "#ffffff", "text": "#1f2933", "muted": "#616e7c",
              "border": "#cbd2d9", "header": "#e9eef1", "disabled": "#a7b4af"},
    "dark": {"bg": "#11181c", "surface": "#1b252b", "text": "#e6ecef", "muted": "#9aa8b1",
             "border": "#34444d", "header": "#25323a", "disabled": "#3f5a52"},
}

TEMPLATE = """
QMainWindow, QDialog, QScrollArea, QScrollArea > QWidget > QWidget { background: @bg@; }
QWidget { color: @text@; font-size: 14px; }
QMessageBox, QInputDialog { background: @bg@; }
QListWidget { background: @surface@; border: 1px solid @border@; border-radius: 6px; }
QListWidget#sidebar { background: transparent; color: white; border: 0; border-radius: 0;
                      font-size: 15px; }
QListWidget#sidebar::item { padding: 13px 18px; }
QListWidget#sidebar::item:selected { background: #1f7a5c; color: white; }
QWidget#side { background: #14342b; }
QWidget#side QLabel, QWidget#side QCheckBox { color: white; background: transparent; }
QWidget#side QCheckBox::indicator { width: 18px; height: 18px; border-radius: 4px;
                                    border: 2px solid #9fb8ae; background: transparent; }
QWidget#side QCheckBox::indicator:checked { background: #4cc38a; border-color: #4cc38a; }
QLabel#brand { font-size: 17px; font-weight: bold; }
QPushButton { background: #1f7a5c; color: white; border: 0;
              border-radius: 6px; padding: 9px 16px; }
QPushButton:hover { background: #17624a; }
QPushButton:disabled { background: @disabled@; }
QLineEdit, QComboBox, QDateEdit, QPlainTextEdit { background: @surface@;
    border: 1px solid @border@; border-radius: 6px; padding: 7px; }
QTableWidget { background: @surface@; border: 1px solid @border@; border-radius: 6px;
               gridline-color: @border@; }
QHeaderView::section { background: @header@; border: 0; padding: 8px; font-weight: bold; }
QFrame#card { background: @surface@; border-radius: 8px; }
QLabel#cardTitle { color: @muted@; font-weight: bold; }
QLabel#cardValue { font-size: 22px; font-weight: bold; }
QLabel#heading { font-size: 24px; font-weight: bold; }
"""


def load_dark() -> bool:
    return QSettings("BiasharaDesk", "BiasharaDesk").value("dark_mode", False, type=bool)


def save_dark(dark: bool) -> None:
    QSettings("BiasharaDesk", "BiasharaDesk").setValue("dark_mode", dark)


def apply_theme(app: QApplication, dark: bool) -> None:
    """Style every window. Charts read the `dark` property when they are drawn."""
    colors = COLORS["dark" if dark else "light"]
    style = TEMPLATE
    for name, value in colors.items():
        style = style.replace(f"@{name}@", value)
    app.setStyle("Fusion")
    app.styleHints().setColorScheme(Qt.ColorScheme.Dark if dark else Qt.ColorScheme.Light)
    app.setProperty("dark", dark)
    app.setStyleSheet(style)

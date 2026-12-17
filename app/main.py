"""Application entry point. `--check` verifies a packaged build."""
import sys
import tempfile
from pathlib import Path

from PySide6.QtWidgets import QApplication

from app.core.paths import database_path
from app.database.connection import build_engine, session_factory, upgrade_database
from app.ui.login import LoginDialog
from app.ui.main_window import STYLE, MainWindow


def main() -> int:
    if "--check" in sys.argv:
        upgrade_database(Path(tempfile.mkdtemp()) / "check.sqlite3")
        return 0
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    path = database_path()
    upgrade_database(path)
    sessions = session_factory(build_engine(path))
    login = LoginDialog(sessions)
    if not login.exec():
        return 0
    window = MainWindow(sessions, login.user)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())

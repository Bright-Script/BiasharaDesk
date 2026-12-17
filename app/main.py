"""Application entry point. `--check` verifies a packaged build."""
import sys
import tempfile
from pathlib import Path

from PySide6.QtCore import QLockFile, Qt, QTimer
from PySide6.QtWidgets import QApplication, QMessageBox

from app.core.paths import database_path
from app.database.connection import build_engine, session_factory, upgrade_database
from app.services.backup import daily_backup
from app.ui.login import LoginDialog
from app.ui.main_window import STYLE, MainWindow


def main() -> int:
    if "--check" in sys.argv:
        upgrade_database(Path(tempfile.mkdtemp()) / "check.sqlite3")
        return 0
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.styleHints().setColorScheme(Qt.ColorScheme.Light)
    app.setStyleSheet(STYLE)
    path = database_path()
    lock = QLockFile(str(path.with_suffix(".lock")))
    lock.setStaleLockTime(0)
    if not lock.tryLock(0):
        QMessageBox.information(None, "BiasharaDesk", "BiasharaDesk is already open.")
        return 0

    def back_up() -> None:
        try:
            daily_backup(path, path.parent.parent / "backups")
        except Exception as problem:  # warn, but let the shop keep working
            QMessageBox.warning(None, "Automatic backup failed", str(problem))

    if path.exists():
        back_up()  # before migrations change anything
    upgrade_database(path)
    sessions = session_factory(build_engine(path))
    login = LoginDialog(sessions)
    if not login.exec():
        return 0
    window = MainWindow(sessions, login.user)
    window.show()
    timer = QTimer(interval=60 * 60 * 1000)
    timer.timeout.connect(back_up)
    timer.start()
    back_up()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())

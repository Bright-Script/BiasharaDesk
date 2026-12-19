"""Application entry point. `--check` verifies a packaged build."""
import sys
import tempfile
from pathlib import Path

from PySide6.QtCore import QLockFile, QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMessageBox

from app.core.paths import asset_path, database_path
from app.database.connection import build_engine, session_factory, upgrade_database
from app.services import activation
from app.services.auth import create_user
from app.services.backup import daily_backup
from app.ui.license_dialog import ActivationDialog
from app.ui.login import LoginDialog
from app.ui.main_window import MainWindow
from app.ui.theme import apply_theme, load_dark


def ensure_license(sessions, folder: Path):
    """Return a valid activation status, asking for a key if needed. None means stop."""
    def read():
        with sessions.begin() as session:
            return activation.current_status(session, folder)

    def submit(text: str):
        with sessions.begin() as session:
            return activation.activate(session, folder, text)

    status = read()
    if not status.ok:
        if not ActivationDialog(status, submit).exec():
            return None
        status = read()
    return status if status.ok else None


def self_check() -> int:
    """Build the main window on a temporary database to prove the install is complete."""
    app = QApplication(sys.argv)
    path = Path(tempfile.mkdtemp()) / "check.sqlite3"
    upgrade_database(path)
    engine = build_engine(path)
    sessions = session_factory(engine)
    with sessions.begin() as session:
        user = create_user(session, None, "check", "check-password", "administrator")
    window = MainWindow(sessions, user)
    window.show()
    app.processEvents()
    window.close()
    engine.dispose()
    return 0


def main() -> int:
    if "--check" in sys.argv:
        return self_check()
    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon(str(asset_path("icon.png"))))
    apply_theme(app, load_dark())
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
    status = ensure_license(sessions, path.parent)
    if status is None:
        return 0
    login = LoginDialog(sessions)
    if not login.exec():
        return 0
    window = MainWindow(sessions, login.user, status)
    window.show()
    timer = QTimer(interval=60 * 60 * 1000)
    timer.timeout.connect(back_up)
    timer.timeout.connect(lambda: ensure_license(sessions, path.parent) or app.quit())
    timer.start()
    back_up()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())

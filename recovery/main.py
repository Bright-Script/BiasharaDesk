"""BiasharaDesk Recovery window."""
import sys
from pathlib import Path

from PySide6.QtCore import QLockFile
from PySide6.QtWidgets import (QApplication, QFileDialog, QLabel, QMessageBox,
                               QPlainTextEdit, QPushButton, QVBoxLayout, QWidget)

from app.core.paths import database_path
from recovery import service


class RecoveryWindow(QWidget):
    def __init__(self, database: Path) -> None:
        super().__init__()
        self.database, self.chosen = database, database
        self.setWindowTitle("BiasharaDesk Recovery")
        self.resize(620, 480)
        self.report = QPlainTextEdit(readOnly=True)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Choose a database or backup, check it, then export or restore."))
        layout.addWidget(self.report)
        for label, action in (("Open a backup or database…", self.choose),
                              ("Export records to Excel and CSV…", self.export),
                              ("Restore the opened backup", self.restore)):
            button = QPushButton(label)
            button.clicked.connect(lambda _=False, run=action: run())
            layout.addWidget(button)
        self.show_report()

    def show_report(self) -> None:
        if not self.chosen.exists():
            self.report.setPlainText(f"No database found at {self.chosen}")
            return
        self.report.setPlainText(service.inspect(self.chosen))

    def choose(self) -> None:
        start = str(self.database.parent.parent / "backups")
        name, _ = QFileDialog.getOpenFileName(self, "Open", start, "Database (*.sqlite3)")
        if name:
            self.chosen = Path(name)
            self.show_report()

    def export(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Save records to")
        if not folder:
            return
        try:
            target = service.export(self.chosen, Path(folder))
        except Exception as problem:  # every failure must reach the user
            QMessageBox.critical(self, "Export failed", str(problem))
        else:
            QMessageBox.information(self, "Exported", f"Saved in {target}")

    def restore(self) -> None:
        if self.chosen.resolve() == self.database.resolve():
            QMessageBox.information(self, "Restore", "Open a backup first.")
            return
        lock = QLockFile(str(self.database.with_suffix(".lock")))
        lock.setStaleLockTime(0)
        if not lock.tryLock(0):
            QMessageBox.warning(self, "Restore", "Close BiasharaDesk first.")
            return
        try:
            answer = QMessageBox.question(
                self, "Restore", "Replace the current data with this backup?")
            if answer != QMessageBox.StandardButton.Yes:
                return
            aside = service.restore(self.chosen, self.database)
        except Exception as problem:
            QMessageBox.critical(self, "Restore failed", str(problem))
        else:
            QMessageBox.information(self, "Restored", f"Done. Old files are in {aside}")
        finally:
            lock.unlock()


def main() -> int:
    if "--check" in sys.argv:
        return 0
    app = QApplication(sys.argv)
    window = RecoveryWindow(database_path())
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())

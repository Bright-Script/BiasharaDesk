"""Administrator screen for backing up and restoring."""
from pathlib import Path

from PySide6.QtWidgets import (QApplication, QFileDialog, QLabel, QMessageBox,
                               QPushButton, QVBoxLayout, QWidget)

from app.services import backup


class BackupPage(QWidget):
    def __init__(self, sessions) -> None:
        super().__init__()
        self.engine = sessions.kw["bind"]
        self.database = Path(self.engine.url.database)
        self.folder = self.database.parent.parent / "backups"
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(
            f"Automatic backups are saved once a day in:\n{self.folder}\n\n"
            "That is on this computer. Also back up to a USB drive regularly.",
            wordWrap=True))
        for label, action in (("Back up to folder or USB…", self.back_up),
                              ("Restore from backup…", self.restore)):
            button = QPushButton(label)
            button.clicked.connect(action)
            layout.addWidget(button)
        layout.addStretch()

    def back_up(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Choose backup folder")
        if not folder:
            return
        try:
            path = backup.create_backup(self.database, Path(folder))
        except Exception as problem:  # any failure must reach the user
            QMessageBox.critical(self, "Backup failed", str(problem))
        else:
            QMessageBox.information(self, "Backup verified", f"Saved {path}")

    def restore(self) -> None:
        name, _ = QFileDialog.getOpenFileName(
            self, "Choose backup", str(self.folder), "Database (*.sqlite3)")
        if not name or QMessageBox.question(
                self, "Restore", "Records entered after this backup will be "
                "replaced. Continue?") != QMessageBox.StandardButton.Yes:
            return
        try:
            self.engine.dispose()
            backup.restore(Path(name), self.database,
                           self.database.parent.parent / "before-restore")
        except Exception as problem:
            QMessageBox.critical(self, "Restore failed", str(problem))
            return
        QMessageBox.information(self, "Restored", "The app will now close. Open it again.")
        QApplication.quit()

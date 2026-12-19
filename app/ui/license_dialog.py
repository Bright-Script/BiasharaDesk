"""Shown when the trial or subscription has ended, or the copy is not activated."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog, QLabel, QLineEdit, QMessageBox,
                               QPushButton, QVBoxLayout)

from app.core import license as licensing


class ActivationDialog(QDialog):
    """`submit(text)` checks a key and returns a LicenseStatus."""

    def __init__(self, status, submit) -> None:
        super().__init__()
        self.submit = submit
        self.setWindowTitle("BiasharaDesk")
        self.setMinimumWidth(480)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(status.message, objectName="heading", wordWrap=True))
        lines = [status.contact.get(key) for key in ("name", "phone", "email")
                 if status.contact.get(key)]
        text = ("To continue, please contact:\n\n" + "\n".join(lines) if lines else
                "Please contact the person who installed BiasharaDesk for you.")
        info = QLabel(text, wordWrap=True)
        info.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(info)
        layout.addWidget(QLabel("Computer ID (give this when asking for a key):"))
        layout.addWidget(QLineEdit(licensing.machine_id(), readOnly=True))
        self.key_box = QLineEdit(placeholderText="Paste your activation key here")
        activate, close = QPushButton("Activate"), QPushButton("Close")
        activate.clicked.connect(self.activate)
        self.key_box.returnPressed.connect(self.activate)
        close.clicked.connect(self.reject)
        for widget in (self.key_box, activate, close,
                       QLabel("Your records are safe and are not deleted.")):
            layout.addWidget(widget)

    def activate(self) -> None:
        status = self.submit(self.key_box.text())
        if status.ok:
            self.accept()
        else:
            QMessageBox.warning(self, "Activation", status.message)

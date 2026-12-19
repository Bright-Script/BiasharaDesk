"""Business details and staff accounts (administrator only)."""
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QFileDialog, QFormLayout,
                               QHBoxLayout, QInputDialog, QLabel, QLineEdit,
                               QMessageBox, QPushButton, QVBoxLayout, QWidget)
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.models.tables import User
from app.services import auth, settings
from app.core import license as licensing
from app.services import activation
from app.ui import branding
from app.ui.reports import fill, make_table


class SettingsPage(QWidget):
    logo_changed = Signal()
    activation_changed = Signal(object)

    def __init__(self, sessions, user) -> None:
        super().__init__()
        self.folder = branding.data_folder(sessions)
        self.sessions, self.user, self.users = sessions, user, []
        with sessions() as session:
            saved = settings.load_settings(session)
        self.business = [QLineEdit(saved[key]) for key in ("business_name", "phone", "footer")]
        business = QFormLayout()
        for label, box in zip(("Business name", "Phone", "Receipt message"), self.business):
            business.addRow(label, box)
        self.preview = QLabel(alignment=Qt.AlignmentFlag.AlignCenter)
        self.preview.setFixedSize(64, 64)
        choose, remove = QPushButton("Choose logo…"), QPushButton("Remove logo")
        choose.clicked.connect(self.choose_logo)
        remove.clicked.connect(self.remove_logo)
        logo_row = QWidget()
        row = QHBoxLayout(logo_row)
        row.setContentsMargins(0, 0, 0, 0)
        for widget in (self.preview, choose, remove):
            row.addWidget(widget)
        row.addStretch()
        self.receipt_logo = QCheckBox("Print the logo on receipts")
        self.receipt_logo.setChecked(saved["logo_on_receipt"] == "1")
        business.addRow("Logo", logo_row)
        business.addRow("", self.receipt_logo)
        self.show_preview()
        save = QPushButton("Save business details")
        save.clicked.connect(self.save_business)
        self.name, self.password, self.role = QLineEdit(), QLineEdit(), QComboBox()
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.role.addItems(["cashier", "manager", "administrator"])
        staff = QFormLayout()
        staff.addRow("Username", self.name)
        staff.addRow("Password", self.password)
        staff.addRow("Role", self.role)
        add = QPushButton("Add user")
        add.clicked.connect(self.add_user)
        self.table = make_table(["Username", "Role", "Status"])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        buttons = QHBoxLayout()
        for label, action in (("Disable / enable", self.toggle), ("Reset password", self.reset)):
            button = QPushButton(label)
            button.clicked.connect(lambda _=False, run=action: run())
            buttons.addWidget(button)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Business", objectName="heading"))
        layout.addLayout(business)
        layout.addWidget(save)
        self.activation_text = QLabel(wordWrap=True)
        computer = QLineEdit(licensing.machine_id(), readOnly=True)
        self.key_box = QLineEdit(placeholderText="Paste a new activation key here")
        activate = QPushButton("Activate")
        activate.clicked.connect(self.activate)
        layout.addWidget(QLabel("Activation", objectName="heading"))
        layout.addWidget(self.activation_text)
        layout.addWidget(QLabel("Computer ID (give this when asking for a key):"))
        for widget in (computer, self.key_box, activate):
            layout.addWidget(widget)
        self.show_activation()
        layout.addWidget(QLabel("Staff accounts", objectName="heading"))
        layout.addLayout(staff)
        layout.addWidget(add)
        layout.addWidget(self.table)
        layout.addLayout(buttons)
        self.refresh()

    def refresh(self) -> None:
        with self.sessions() as session:
            self.users = list(session.scalars(select(User).order_by(User.username)))
        self.table.clearSelection()
        fill(self.table, [(u.username, u.role, "Active" if u.is_active else "Disabled")
                          for u in self.users])

    def run(self, work) -> bool:
        """Run a change in one transaction and report any problem."""
        try:
            with self.sessions.begin() as session:
                work(session)
        except (ValueError, PermissionError) as problem:
            QMessageBox.warning(self, "Not saved", str(problem))
            return False
        except IntegrityError:
            QMessageBox.warning(self, "Not saved", "That username already exists.")
            return False
        self.refresh()
        return True

    def save_business(self) -> None:
        values = [box.text() for box in self.business]
        if self.run(lambda s: settings.save_settings(
                s, self.user, *values, self.receipt_logo.isChecked())):
            QMessageBox.information(self, "Saved", "Business details saved.")

    def show_activation(self, status=None) -> None:
        if status is None:
            with self.sessions.begin() as session:
                status = activation.current_status(session, self.folder)
        if status.expires:
            text = (f"{status.kind.capitalize()}: valid until {status.expires:%d %B %Y}"
                    f" ({status.days_left} days left)")
        else:
            text = "Fully activated: no end date" if status.ok else status.message
        self.activation_text.setText(text if status.ok else status.message)

    def activate(self) -> None:
        with self.sessions.begin() as session:
            status = activation.activate(session, self.folder, self.key_box.text())
        if not status.ok:
            QMessageBox.warning(self, "Activation", status.message)
            return
        self.key_box.clear()
        self.show_activation(status)
        self.activation_changed.emit(status)
        QMessageBox.information(self, "Activation", "Activated. Thank you!")

    def show_preview(self) -> None:
        pixmap = branding.logo_pixmap(self.folder).scaled(
            64, 64, Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation)
        self.preview.setPixmap(pixmap)

    def choose_logo(self) -> None:
        name, _ = QFileDialog.getOpenFileName(
            self, "Choose logo", "", "Pictures (*.png *.jpg *.jpeg *.bmp)")
        if not name:
            return
        try:
            branding.save_logo(self.folder, name)
        except (ValueError, OSError) as problem:
            QMessageBox.warning(self, "Logo not saved", str(problem))
            return
        self.show_preview()
        self.logo_changed.emit()

    def remove_logo(self) -> None:
        branding.remove_logo(self.folder)
        self.show_preview()
        self.logo_changed.emit()

    def add_user(self) -> None:
        if self.run(lambda s: auth.create_user(
                s, self.user, self.name.text(), self.password.text(),
                self.role.currentText())):
            self.name.clear()
            self.password.clear()

    def selected(self) -> User | None:
        rows = self.table.selectionModel().selectedRows()
        return self.users[rows[0].row()] if rows else None

    def toggle(self) -> None:
        if user := self.selected():
            self.run(lambda s: auth.set_active(s, self.user, user.id, not user.is_active))

    def reset(self) -> None:
        if not (user := self.selected()):
            return
        password, ok = QInputDialog.getText(
            self, "Reset password", f"New password for {user.username}",
            QLineEdit.EchoMode.Password)
        if ok:
            self.run(lambda s: auth.reset_password(s, self.user, user.id, password))

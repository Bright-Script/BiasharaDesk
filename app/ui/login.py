"""Sign-in dialog; on first run it creates the administrator."""
from PySide6.QtWidgets import (QDialog, QFormLayout, QLabel, QLineEdit,
                               QPushButton)
from sqlalchemy import func, select

from app.models.tables import User
from app.services.auth import authenticate, create_user


class LoginDialog(QDialog):
    def __init__(self, sessions) -> None:
        super().__init__()
        self.sessions = sessions
        self.user: User | None = None
        with sessions() as session:
            self.first_run = not session.scalar(select(func.count(User.id)))
        title = "Create administrator" if self.first_run else "Sign in"
        self.setWindowTitle(f"BiasharaDesk – {title}")
        self.setMinimumWidth(360)
        self.username, self.password = QLineEdit(), QLineEdit()
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.error = QLabel(wordWrap=True)
        button = QPushButton(title)
        button.clicked.connect(self.submit)
        form = QFormLayout(self)
        form.addRow("Username", self.username)
        form.addRow("Password", self.password)
        form.addRow(self.error)
        form.addRow(button)

    def submit(self) -> None:
        name, secret = self.username.text(), self.password.text()
        try:
            with self.sessions.begin() as session:
                if self.first_run:
                    self.user = create_user(session, None, name, secret, "administrator")
                else:
                    self.user = authenticate(session, name, secret)
        except (ValueError, PermissionError) as problem:
            self.error.setText(str(problem))
            return
        if self.user:
            self.accept()
        else:
            self.error.setText("Wrong username or password.")

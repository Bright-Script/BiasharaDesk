from PySide6.QtWidgets import QApplication

from app.database.connection import build_engine, session_factory, upgrade_database
from app.services.auth import create_user
from app.ui import theme
from app.ui.main_window import MainWindow


def test_dark_mode_switch(qtbot, monkeypatch, tmp_path):
    saved = []
    monkeypatch.setattr(theme, "save_dark", saved.append)
    path = tmp_path / "t.sqlite3"
    upgrade_database(path)
    db = session_factory(build_engine(path))
    with db.begin() as s:
        user = create_user(s, None, "owner", "secret-pass", "administrator")
    theme.apply_theme(QApplication.instance(), False)
    window = MainWindow(db, user)
    qtbot.addWidget(window)
    window.dark_box.setChecked(True)
    assert saved == [True] and QApplication.instance().property("dark") is True
    assert "#11181c" in QApplication.instance().styleSheet()
    theme.apply_theme(QApplication.instance(), False)

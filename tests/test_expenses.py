from PySide6.QtWidgets import QMessageBox

from app.database.connection import build_engine, session_factory, upgrade_database
from app.services.auth import create_user
from app.ui.expenses import ExpensesPage


def test_add_and_void_expense(qtbot, monkeypatch, tmp_path):
    path = tmp_path / "e.sqlite3"
    upgrade_database(path)
    db = session_factory(build_engine(path))
    with db.begin() as s:
        user = create_user(s, None, "owner", "secret-pass", "administrator")
    page = ExpensesPage(db, user)
    qtbot.addWidget(page)
    page.amount.setText("1500.50")
    page.add()
    assert page.total.text() == "Total: KSh 1,500.50"
    monkeypatch.setattr(QMessageBox, "question",
                        lambda *a: QMessageBox.StandardButton.Yes)
    page.table.selectRow(0)
    page.void()
    assert page.total.text() == "Total: KSh 0.00"

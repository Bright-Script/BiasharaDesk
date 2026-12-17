from app.database.connection import build_engine, session_factory, upgrade_database
from app.services.products import archive_product, create_product, search_products
from app.ui.login import LoginDialog
from app.ui.main_window import MainWindow


def test_login_then_product_screen(qtbot, tmp_path):
    path = tmp_path / "ui.sqlite3"
    upgrade_database(path)
    sessions = session_factory(build_engine(path))
    login = LoginDialog(sessions)
    qtbot.addWidget(login)
    login.username.setText("owner")
    login.password.setText("short")
    login.submit()
    assert login.user is None and "8 to 72" in login.error.text()
    login.password.setText("secret-pass")
    login.submit()
    with sessions.begin() as s:
        item = create_product(s, login.user, code="A1", name="Sugar",
                              cost="100", price="130")
    window = MainWindow(sessions, login.user)
    qtbot.addWidget(window)
    with sessions.begin() as s:
        assert search_products(s, "sug") and not search_products(s, "%")
        archive_product(s, login.user, item.id)
        assert not search_products(s)

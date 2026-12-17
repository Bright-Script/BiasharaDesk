from datetime import date

from app.database.connection import build_engine, session_factory, upgrade_database
from app.services.auth import create_user
from app.services.dashboard import build_dashboard
from app.services.products import create_product
from app.services.sales import checkout
from app.ui.main_window import MainWindow


def test_dashboard(qtbot, tmp_path):
    path = tmp_path / "d.sqlite3"
    upgrade_database(path)
    db = session_factory(build_engine(path))
    with db.begin() as s:
        user = create_user(s, None, "owner", "secret-pass", "administrator")
        key = create_product(s, user, code="A", name="Oil", cost="40",
                             price="60", opening_stock="5").id
        checkout(s, user, "t", {key: 2000}, cash=12000)
    window = MainWindow(db, user)
    qtbot.addWidget(window)
    with db() as s:
        data = build_dashboard(s, user, date.today())
    assert (data["stock_value"], data["top"][0][2], len(data["recent"])) == (12000, 12000, 1)

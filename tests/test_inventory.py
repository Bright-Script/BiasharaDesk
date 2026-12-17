import pytest
from PySide6.QtWidgets import QInputDialog

from app.database.connection import build_engine, session_factory, upgrade_database
from app.models.tables import Product
from app.services import inventory
from app.services.auth import create_user
from app.services.products import create_product
from app.ui.inventory import InventoryPage


def test_stock_changes_and_screen(qtbot, monkeypatch, tmp_path):
    path = tmp_path / "i.sqlite3"
    upgrade_database(path)
    db = session_factory(build_engine(path))
    with db.begin() as s:
        user = create_user(s, None, "owner", "secret-pass", "administrator")
        key = create_product(s, user, code="A", name="Nails", cost="1", price="2").id
    with db.begin() as s:
        inventory.change_stock(s, user, key, 5000, "delivery")
        for bad in (lambda: inventory.change_stock(s, user, key, -6000, "damaged"),
                    lambda: inventory.set_counted_stock(s, user, key, 1000, 999)):
            with pytest.raises(ValueError):
                bad()
    page = InventoryPage(db, user)
    qtbot.addWidget(page)
    page.table.selectRow(0)
    answers = iter([("3", True), ("new delivery", True), ("7", True)])
    monkeypatch.setattr(QInputDialog, "getText", lambda *a, **k: next(answers))
    page.move(1)
    page.table.selectRow(0)
    page.count()
    with db() as s:
        assert s.get(Product, key).quantity_milli == 7000
        assert [m.change_milli for m, _ in inventory.history(s, key)] == [-1000, 3000, 5000]

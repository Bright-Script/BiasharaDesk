import pytest

from app.database.connection import build_engine, session_factory, upgrade_database
from app.models.tables import Product
from app.services.auth import create_user
from app.services.history import list_sales, void_sale
from app.services.products import create_product
from app.services.sales import checkout
from app.ui.history import HistoryPage


def test_reverse_sale_once(qtbot, tmp_path):
    path = tmp_path / "h.sqlite3"
    upgrade_database(path)
    db = session_factory(build_engine(path))
    with db.begin() as s:
        user = create_user(s, None, "owner", "secret-pass", "administrator")
        till = create_user(s, user, "till", "secret-pass", "cashier")
        key = create_product(s, user, code="A", name="Oil", cost="40",
                             price="60", opening_stock="5").id
        sale = checkout(s, user, "t1", {key: 2000}, mpesa=12000, reference="ABC1")
        with pytest.raises(PermissionError):
            void_sale(s, till, sale.id, "mistake")
        void_sale(s, user, sale.id, "mistake")
        with pytest.raises(ValueError):
            void_sale(s, user, sale.id, "again")
        assert list_sales(s, till) == []
        checkout(s, user, "t2", {key: 1000}, mpesa=6000, reference="ABC1")
    with db() as s:
        assert s.get(Product, key).quantity_milli == 4000
    page = HistoryPage(db, user)
    qtbot.addWidget(page)
    assert page.table.rowCount() == 2

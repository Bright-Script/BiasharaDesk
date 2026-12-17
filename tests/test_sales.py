import pytest

from app.database.connection import build_engine, session_factory, upgrade_database
from app.models.tables import Product
from app.services.auth import create_user
from app.services.products import create_product
from app.services.sales import checkout


def test_checkout(tmp_path):
    path = tmp_path / "s.sqlite3"
    upgrade_database(path)
    db = session_factory(build_engine(path))
    with db.begin() as s:
        user = create_user(s, None, "owner", "secret-pass", "administrator")
        key = create_product(s, user, code="A", name="Rope", cost="50",
                             price="80", opening_stock="10").id
    with pytest.raises(ValueError):  # underpaid: stock must roll back
        with db.begin() as s:
            checkout(s, user, "t1", {key: 2500}, cash=100)
    for _ in range(2):  # a repeated click sells only once
        with db.begin() as s:
            sale = checkout(s, user, "t2", {key: 2500}, cash=15000,
                            mpesa=10000, reference="qab1")
    assert (sale.total_cents, sale.change_cents) == (20000, 5000)
    with db() as s:
        assert s.get(Product, key).quantity_milli == 7500
    with pytest.raises(ValueError):
        with db.begin() as s:
            checkout(s, user, "t3", {key: 8000}, cash=100000)

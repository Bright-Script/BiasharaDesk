import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.database.connection import build_engine, session_factory, upgrade_database
from app.models.tables import InventoryMovement
from app.services.auth import authenticate, create_user
from app.services.products import create_product, to_units


@pytest.fixture
def db(tmp_path):
    path = tmp_path / "test.sqlite3"
    upgrade_database(path)
    upgrade_database(path)  # a second start-up must be harmless
    return session_factory(build_engine(path))


def admin(session):
    return create_user(session, None, "Admin", "secret-pass", "administrator")


def test_login(db):
    with db.begin() as s:
        admin(s)
        assert authenticate(s, "admin", "secret-pass")
        assert authenticate(s, "admin", "wrong-pass") is None


def test_cashier_cannot_add_products(db):
    with db.begin() as s:
        cashier = create_user(s, admin(s), "till", "secret-pass", "cashier")
        with pytest.raises(PermissionError):
            create_product(s, cashier, code="A", name="Sugar", cost="1", price="2")


def test_duplicate_code_rolls_back_everything(db):
    with pytest.raises(IntegrityError):
        with db.begin() as s:
            user = admin(s)
            for _ in range(2):
                create_product(s, user, code="A", name="Sugar", cost="1",
                               price="2", opening_stock="5")
    with db() as s:
        assert s.scalar(select(func.count(InventoryMovement.id))) == 0


def test_amounts():
    assert to_units("12.50", 2) == 1250
    for bad in ("1.005", "-1", "NaN"):
        with pytest.raises(ValueError):
            to_units(bad, 2)


def test_product_codes_are_automatic(db):
    with db.begin() as s:
        user = admin(s)
        first = create_product(s, user, name="Sugar", cost="1", price="2")
        create_product(s, user, code="P00003", name="Salt", cost="1", price="2")
        second = create_product(s, user, name="Rice", cost="1", price="2")
        third = create_product(s, user, name="Beans", cost="1", price="2")
        assert (first.code, second.code, third.code) == ("P00001", "P00004", "P00005")

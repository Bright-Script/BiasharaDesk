from app.database.connection import build_engine, session_factory, upgrade_database
from app.services.auth import create_user
from app.services.products import create_product
from app.ui.products import ProductDialog, ProductsPage


def test_dialog_has_no_code_when_adding(qtbot, tmp_path):
    path = tmp_path / "d.sqlite3"
    upgrade_database(path)
    db = session_factory(build_engine(path))
    with db.begin() as s:
        user = create_user(s, None, "owner", "secret-pass", "administrator")
        product = create_product(s, user, name="Sugar", cost="1", price="2")
    adding = ProductDialog(None, lambda values: values)
    qtbot.addWidget(adding)
    assert "code" not in adding.inputs
    editing = ProductDialog(None, lambda values: values, product)
    qtbot.addWidget(editing)
    assert editing.inputs["code"].isReadOnly() and editing.inputs["code"].text() == "P00001"
    adding.inputs["name"].setText("Rice")
    adding.submit()
    assert adding.result["name"] == "Rice"

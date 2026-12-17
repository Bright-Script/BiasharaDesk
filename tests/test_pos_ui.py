from PySide6.QtCore import Qt

from app.database.connection import build_engine, session_factory, upgrade_database
from app.services.auth import create_user
from app.services.products import create_product
from app.ui.pos import PosPage


def test_suggestion_click_and_add_button(qtbot, tmp_path):
    path = tmp_path / "p.sqlite3"
    upgrade_database(path)
    db = session_factory(build_engine(path))
    with db.begin() as s:
        user = create_user(s, None, "owner", "secret-pass", "administrator")
        key = create_product(s, user, code="A", name="Oil", cost="40",
                             price="60", opening_stock="5").id
    page = PosPage(db, user)
    qtbot.addWidget(page)
    page.show()
    qtbot.keyClicks(page.scan, "oi")
    assert page.suggestions.count() == 1
    rect = page.suggestions.visualItemRect(page.suggestions.item(0))
    qtbot.mouseClick(page.suggestions.viewport(), Qt.MouseButton.LeftButton,
                     pos=rect.center())
    page.scan.setText("A")
    page.find()
    assert page.cart == {key: 2000} and page.suggestions.isHidden()

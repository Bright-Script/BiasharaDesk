import pytest
from PySide6.QtGui import QColor, QImage

from app.database.connection import build_engine, session_factory, upgrade_database
from app.services import settings
from app.services.auth import create_user
from app.ui import branding
from app.ui.main_window import MainWindow
from app.ui.pos import show_receipt


def test_logo_flow(qtbot, monkeypatch, tmp_path):
    path = tmp_path / "b.sqlite3"
    upgrade_database(path)
    db = session_factory(build_engine(path))
    with db.begin() as s:
        user = create_user(s, None, "owner", "secret-pass", "administrator")
        settings.save_settings(s, user, "Shop", "", "", True)
        shop = settings.load_settings(s)
    picture = QImage(600, 300, QImage.Format.Format_RGB32)
    picture.fill(QColor("orange"))
    source = tmp_path / "mine.jpg"
    picture.save(str(source))
    bad = tmp_path / "notes.jpg"
    bad.write_text("not a picture")
    with pytest.raises(ValueError):
        branding.save_logo(tmp_path, str(bad))
    assert branding.receipt_logo(db, shop) is None
    branding.save_logo(tmp_path, str(source))
    assert QImage(str(tmp_path / "logo.png")).width() == 256
    assert branding.receipt_logo(db, shop) == tmp_path / "logo.png"
    window = MainWindow(db, user)
    qtbot.addWidget(window)
    assert not window.windowIcon().isNull()
    window.load_logo()
    shop["logo"] = branding.receipt_logo(db, shop)
    monkeypatch.setattr("app.ui.pos.QDialog.exec", lambda self: 0)
    from types import SimpleNamespace
    from datetime import datetime
    sale = SimpleNamespace(id=1, created_at=datetime(2026, 12, 18, 9, 0), total_cents=100,
                           change_cents=0)
    show_receipt(window, sale, [], "Cash", {**shop, "business_name": "Shop"})
    branding.remove_logo(tmp_path)
    assert branding.current_logo(tmp_path) is None

import pytest

from app.database.connection import build_engine, session_factory, upgrade_database
from app.services import auth, settings
from app.ui.settings import SettingsPage


def test_staff_and_business_details(qtbot, tmp_path):
    path = tmp_path / "s.sqlite3"
    upgrade_database(path)
    db = session_factory(build_engine(path))
    with db.begin() as s:
        owner = auth.create_user(s, None, "owner", "secret-pass", "administrator")
    page = SettingsPage(db, owner)
    qtbot.addWidget(page)
    page.name.setText("till1")
    page.password.setText("secret-pass")
    page.add_user()
    till = next(u for u in page.users if u.username == "till1")
    with db.begin() as s:
        with pytest.raises(ValueError):
            auth.set_active(s, owner, owner.id, False)
        auth.set_active(s, owner, till.id, False)
        assert auth.authenticate(s, "till1", "secret-pass") is None
        settings.save_settings(s, owner, "Mama Shop", "0712 345 678", "Asante")
        assert settings.load_settings(s)["phone"] == "+254712345678"

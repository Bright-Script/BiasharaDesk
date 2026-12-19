from datetime import date, datetime, timedelta, timezone

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from PySide6.QtWidgets import QLabel, QMessageBox

from app.core import developer
from app.core import license as lic
from app.database.connection import build_engine, session_factory, upgrade_database
from app.services import activation
from app.ui.license_dialog import ActivationDialog
from app.ui.settings import SettingsPage

KEY = Ed25519PrivateKey.generate()
PRIVATE = KEY.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                            serialization.NoEncryption())
PUBLIC = KEY.public_key().public_bytes(
    serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo).decode()
CONTACT = {"name": "Dev", "phone": "+254700000000", "email": "dev@example.com"}
NOON = datetime(2027, 1, 10, 9, 0, tzinfo=timezone.utc)  # noon in Kenya


@pytest.fixture(autouse=True)
def developer_identity(monkeypatch):
    monkeypatch.setattr(developer, "PUBLIC_KEY_PEM", PUBLIC)
    monkeypatch.setattr(developer, "CONTACT", CONTACT)


def key(kind="trial", expires=date(2027, 1, 14), machine=None):
    return lic.make_key(kind, None if kind == "full" else expires, machine, PRIVATE)


def test_keys_are_long_and_trials_end_at_kenyan_midnight():
    text = key()
    assert text.startswith("BD1-") and len(text) > 150
    assert (lic.check_activation([text], NOON, None).ok,
            lic.check_activation([text], NOON, None).days_left) == (True, 4)
    last_minute = datetime(2027, 1, 14, 20, 59, tzinfo=timezone.utc)  # 23:59 in Kenya
    assert lic.check_activation([text], last_minute, None).days_left == 0
    ended = lic.check_activation([text], datetime(2027, 1, 14, 21, 0, tzinfo=timezone.utc), None)
    assert not ended.ok and "14 January 2027" in ended.message and ended.contact == CONTACT


def test_full_key_never_ends_and_longest_key_wins():
    assert lic.check_activation([key("full")], NOON + timedelta(days=9000), None).ok
    old, new = key(expires=date(2027, 1, 5)), key("subscription", date(2027, 4, 5))
    status = lic.check_activation([old, new], NOON, None)
    assert status.ok and status.kind == "subscription"
    assert lic.best_key([old, new]) == lic.canonical(new)


def test_forged_foreign_malformed_and_clock_tricks_are_refused():
    text = key()
    flipped = text[:-3] + ("A" if text[-3] != "A" else "B") + text[-2:]
    other = Ed25519PrivateKey.generate().private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption())
    forged = lic.make_key("full", None, None, other)
    for bad in (flipped, forged, "BD1-HELLO", "", "random text"):
        assert not lic.check_activation([bad], NOON, None).ok
    assert "another computer" in lic.check_activation(
        [key(machine="AAAA-AAAA-AAAA-AAAA")], NOON, None).message
    assert lic.check_activation([key(machine=lic.machine_id())], NOON, None).ok
    assert not lic.check_activation([text], NOON, NOON + timedelta(days=5)).ok
    assert lic.canonical(" " + text.lower().replace("-", " ") + "\n") == lic.canonical(text)


def test_activation_service_dialog_and_settings(qtbot, monkeypatch, tmp_path):
    for name in ("information", "warning"):
        monkeypatch.setattr(QMessageBox, name, lambda *args: None)
    path = tmp_path / "a.sqlite3"
    upgrade_database(path)
    db = session_factory(build_engine(path))
    folder = tmp_path
    with db.begin() as s:
        assert not activation.current_status(s, folder).ok
        expired = activation.activate(s, folder, key(expires=date(2020, 2, 1)))
        assert not expired.ok and "ended" in expired.message
        assert activation.stored_keys(s, folder) == []
        trial_end = datetime.now(timezone.utc).date() + timedelta(days=5)
        assert activation.activate(s, folder, key(expires=trial_end)).ok
        # time can be added at any moment, and a shorter key never replaces a longer one
        assert activation.activate(s, folder, key("subscription", trial_end + timedelta(days=90))).ok
        assert activation.activate(s, folder, key(expires=trial_end)).kind == "subscription"
        (folder / activation.KEY_FILE).unlink()  # deleting one copy changes nothing
        assert activation.current_status(s, folder).ok
    status = lic.check_activation([], NOON, None)
    seen = []
    dialog = ActivationDialog(status, lambda text: seen.append(text) or status)
    qtbot.addWidget(dialog)
    shown = " ".join(label.text() for label in dialog.findChildren(QLabel))
    assert "+254700000000" in shown and "dev@example.com" in shown
    from app.services.auth import create_user
    with db.begin() as s:
        owner = create_user(s, None, "owner", "secret-pass", "administrator")
    page = SettingsPage(db, owner)
    qtbot.addWidget(page)
    page.key_box.setText(key("full"))
    with qtbot.waitSignal(page.activation_changed):
        page.activate()
    assert "no end date" in page.activation_text.text()

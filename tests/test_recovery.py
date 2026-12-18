from app.database.connection import build_engine, session_factory, upgrade_database
from app.services.auth import create_user
from app.services.backup import create_backup, verify
from recovery import service
from recovery.main import RecoveryWindow


def test_recover_a_damaged_database(qtbot, tmp_path):
    database = tmp_path / "data" / "live.sqlite3"
    database.parent.mkdir()
    upgrade_database(database)
    engine = build_engine(database)
    with session_factory(engine).begin() as s:
        create_user(s, None, "owner", "secret-pass", "administrator")
    engine.dispose()
    saved = create_backup(database, tmp_path / "backups")
    database.write_bytes(b"damaged" * 500)
    window = RecoveryWindow(database)
    qtbot.addWidget(window)
    assert "FAILED" in window.report.toPlainText()
    aside = service.restore(saved, database)
    verify(database)
    assert (aside / "live.sqlite3").read_bytes().startswith(b"damaged")
    target = service.export(database, tmp_path / "out")
    text = (target / "users.csv").read_text(encoding="utf-8-sig")
    assert "owner" in text and "password_hash" not in text
    assert (target / "records.xlsx").exists()

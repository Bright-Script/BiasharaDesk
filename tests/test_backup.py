import sqlite3

import pytest

from app.database.connection import build_engine, session_factory, upgrade_database
from app.services import backup
from app.services.auth import create_user


def usernames(path):
    with sqlite3.connect(path) as db:
        return [row[0] for row in db.execute("SELECT username FROM users")]


def test_backup_restore_and_corruption(tmp_path):
    live = tmp_path / "live.sqlite3"
    upgrade_database(live)
    with session_factory(build_engine(live)).begin() as s:
        create_user(s, None, "owner", "secret-pass", "administrator")
    saved = backup.create_backup(live, tmp_path / "out")  # while WAL is active
    with sqlite3.connect(live) as db:
        db.execute("DELETE FROM users")
    bad = tmp_path / "bad.sqlite3"
    bad.write_bytes(b"not a database" * 100)
    with pytest.raises(ValueError):
        backup.restore(bad, live, tmp_path / "safety")
    assert usernames(live) == []
    backup.restore(saved, live, tmp_path / "safety")
    assert usernames(live) == ["owner"]


def test_prune_keeps_recent_history(tmp_path):
    for day in range(1, 29):
        (tmp_path / f"biasharadesk-202611{day:02d}-120000-000000.sqlite3").touch()
    backup.prune(tmp_path, days=7, weeks=4, months=1)
    left = sorted(p.name[13:21] for p in tmp_path.iterdir())
    assert left[-7:] == [f"202611{d}" for d in range(22, 29)]
    assert 7 < len(left) < 12

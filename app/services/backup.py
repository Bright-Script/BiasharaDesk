"""Verified backups with SQLite's Online Backup API."""
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

from alembic.script import ScriptDirectory

ROOT = Path(__file__).resolve().parents[2]
PATTERN = "biasharadesk-*.sqlite3"
STAMP = "%Y%m%d-%H%M%S-%f"


def _open_readonly(path: Path) -> sqlite3.Connection:
    return sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)


def verify(path: Path) -> None:
    """Raise ValueError unless the file is a healthy database this app can open."""
    known = {r.revision for r in ScriptDirectory(str(ROOT / "migrations")).walk_revisions()}
    try:
        with closing(_open_readonly(path)) as db:
            healthy = db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
            revision = db.execute("SELECT version_num FROM alembic_version").fetchone()
            db.execute("SELECT count(*) FROM users")
    except sqlite3.Error:
        raise ValueError(f"{path.name} is damaged or not a BiasharaDesk backup.") from None
    if not healthy or not revision or revision[0] not in known:
        raise ValueError(f"{path.name} is damaged or from a newer version.")


def _copy(source: Path, target: Path) -> None:
    with closing(_open_readonly(source)) as src, closing(sqlite3.connect(target)) as dst:
        src.backup(dst)
        dst.execute("PRAGMA journal_mode=DELETE")  # one self-contained file


def create_backup(database: Path, folder: Path) -> Path:
    """Write a new verified backup. Unfinished files are never left looking valid."""
    folder.mkdir(parents=True, exist_ok=True)
    final = folder / f"biasharadesk-{datetime.now():{STAMP}}.sqlite3"
    part = final.with_suffix(".part")
    try:
        _copy(database, part)
        verify(part)
        part.replace(final)
    finally:
        part.unlink(missing_ok=True)
    return final


def _taken(path: Path) -> datetime:
    return datetime.strptime(path.stem.removeprefix("biasharadesk-"), STAMP)


def prune(folder: Path, days: int = 7, weeks: int = 4, months: int = 12) -> None:
    """Keep the newest backup of each recent day, week and month."""
    newest_first = sorted(folder.glob(PATTERN), key=_taken, reverse=True)
    keep: set[Path] = set(newest_first[:1])
    for limit, period in ((days, lambda t: t.date()),
                          (weeks, lambda t: tuple(t.isocalendar())[:2]),
                          (months, lambda t: (t.year, t.month))):
        chosen: dict = {}
        for path in newest_first:
            chosen.setdefault(period(_taken(path)), path)
        keep.update(list(chosen.values())[:limit])
    for path in set(newest_first) - keep:
        path.unlink()


def daily_backup(database: Path, folder: Path) -> None:
    """Back up once per day, then apply retention."""
    today = datetime.now().date()
    if not any(_taken(p).date() == today for p in folder.glob(PATTERN)):
        create_backup(database, folder)
        prune(folder)


def restore(source: Path, database: Path, safety_folder: Path) -> Path:
    """Replace the data with `source`, after saving the current data."""
    verify(source)
    safety = create_backup(database, safety_folder)
    with closing(_open_readonly(source)) as src, closing(sqlite3.connect(database)) as dst:
        src.backup(dst)
    return safety

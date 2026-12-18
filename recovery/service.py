"""Recovery work. Uses plain sqlite3, so it does not depend on the main app's database layer."""
import csv
import shutil
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook

from app.services.backup import create_backup, verify

HIDDEN = {"password_hash"}


def _read(path: Path) -> sqlite3.Connection:
    return sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)


def read_tables(path: Path) -> tuple[dict[str, tuple[list, list]], list[str]]:
    """Return {table: (columns, rows)} and the names of tables that could not be read."""
    tables, failed = {}, []
    with closing(_read(path)) as db:
        names = [r[0] for r in db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' "
            "AND name NOT LIKE 'sqlite_%' AND name != 'alembic_version' ORDER BY name")]
        for name in names:
            try:
                info = db.execute(f'PRAGMA table_info("{name}")').fetchall()
                columns = [c[1] for c in info if c[1] not in HIDDEN]
                select = ", ".join(f'"{c}"' for c in columns)
                tables[name] = (columns, db.execute(f'SELECT {select} FROM "{name}"').fetchall())
            except sqlite3.Error:
                failed.append(name)
    return tables, failed


def inspect(path: Path) -> str:
    """A plain report: health and how many records can be read."""
    try:
        verify(path)
        status = "PASSED"
    except ValueError as problem:
        status = f"FAILED - {problem}"
    lines = [f"File: {path}", f"Health check: {status}"]
    try:
        tables, failed = read_tables(path)
    except sqlite3.Error as problem:
        return "\n".join(lines + [f"Cannot read any records: {problem}"])
    lines += [f"  {name}: {len(rows)} records" for name, (_, rows) in tables.items()]
    lines += [f"  {name}: COULD NOT BE READ" for name in failed]
    return "\n".join(lines)


def restore(source: Path, database: Path) -> Path:
    """Install a verified backup. Current files are moved aside, never overwritten."""
    part = create_backup(source, database.parent / "incoming")  # verifies the copy
    aside = database.parent.parent / "before-restore" / f"{datetime.now():%Y%m%d-%H%M%S-%f}"
    aside.mkdir(parents=True)
    moved = []
    try:
        for suffix in ("", "-wal", "-shm"):
            current = Path(f"{database}{suffix}")
            if current.exists():
                shutil.move(current, aside / current.name)
                moved.append(current)
        shutil.move(part, database)
    except OSError:
        for current in moved:
            shutil.move(aside / current.name, current)
        raise
    return aside


def _safe(value):
    """Stop spreadsheet programs treating stored text as a formula."""
    if isinstance(value, str) and value.startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def export(path: Path, folder: Path) -> Path:
    """Write readable tables to one Excel file and one CSV file per table."""
    tables, _ = read_tables(path)
    target = folder / f"recovered-{datetime.now():%Y%m%d-%H%M%S}"
    target.mkdir(parents=True)
    book = Workbook()
    book.remove(book.active)
    for name, (columns, rows) in tables.items():
        sheet = book.create_sheet(name[:31])
        with open(target / f"{name}.csv", "w", newline="", encoding="utf-8-sig") as handle:
            writer = csv.writer(handle)
            for row in [columns, *rows]:
                clean = [_safe(v) for v in row]
                writer.writerow(clean)
                sheet.append(clean)
    book.save(target / "records.xlsx")
    return target

"""Create a migration from changes to app/models/tables.py.

Usage: python scripts/new_migration.py "describe the change"
"""
import sys
import tempfile
from pathlib import Path

from alembic import command
from alembic.config import Config

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main(message: str) -> None:
    versions = ROOT / "migrations" / "versions"
    number = len(list(versions.glob("[0-9]*.py"))) + 1
    scratch = Path(tempfile.mkdtemp()) / "scratch.sqlite3"
    config = Config()
    config.set_main_option("script_location", str(ROOT / "migrations"))
    config.set_main_option("sqlalchemy.url", f"sqlite:///{scratch}")
    command.upgrade(config, "head")  # a copy of the current schema to compare against
    command.revision(config, message, autogenerate=True, rev_id=f"{number:04d}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])

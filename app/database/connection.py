"""SQLite engine, safety settings and migrations."""
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker

ROOT = Path(__file__).resolve().parents[2]


def build_engine(path: Path) -> Engine:
    """Create an engine with foreign keys, WAL and a busy timeout."""
    engine = create_engine(f"sqlite:///{path}")

    @event.listens_for(engine, "connect")
    def set_pragmas(connection, _record) -> None:
        for pragma in ("foreign_keys=ON", "journal_mode=WAL", "busy_timeout=5000"):
            connection.execute(f"PRAGMA {pragma}")

    return engine


def session_factory(engine: Engine) -> sessionmaker[Session]:
    """Sessions used as `with factory.begin() as session:` commit or roll back."""
    return sessionmaker(engine, expire_on_commit=False)


def upgrade_database(path: Path) -> None:
    """Apply pending migrations without destroying existing data."""
    config = Config()
    config.set_main_option("script_location", str(ROOT / "migrations"))
    config.set_main_option("sqlalchemy.url", f"sqlite:///{path}")
    command.upgrade(config, "head")

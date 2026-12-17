"""Temporary console start-up: prepares the database and first administrator."""
from getpass import getpass

from sqlalchemy import func, select

from app.core.paths import database_path
from app.database.connection import build_engine, session_factory, upgrade_database
from app.models.tables import User
from app.services.auth import create_user


def main() -> None:
    path = database_path()
    upgrade_database(path)
    with session_factory(build_engine(path)).begin() as session:
        if not session.scalar(select(func.count(User.id))):
            create_user(session, None, input("Admin username: "),
                        getpass("Password (8+ characters): "), "administrator")
    print(f"Database ready: {path}")


if __name__ == "__main__":
    main()

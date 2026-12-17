"""Where BiasharaDesk keeps its data (never inside the install folder)."""
import sys
from pathlib import Path

from platformdirs import site_data_dir, user_data_dir


def database_path() -> Path:
    """Return the database file path, creating its folder if needed."""
    locate = site_data_dir if sys.platform == "win32" else user_data_dir
    folder = Path(locate("BiasharaDesk", appauthor=False)) / "data"
    folder.mkdir(parents=True, exist_ok=True)
    return folder / "biasharadesk.sqlite3"

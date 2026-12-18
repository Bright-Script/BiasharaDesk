"""The shop's own logo, kept in the data folder next to the database."""
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap

from app.core.paths import asset_path

LOGO_NAME = "logo.png"
MAX_SIDE = 256


def data_folder(sessions) -> Path:
    return Path(sessions.kw["bind"].url.database).parent


def current_logo(folder: Path) -> Path | None:
    path = folder / LOGO_NAME
    return path if path.exists() else None


def save_logo(folder: Path, source: str) -> Path:
    """Shrink the chosen picture to a PNG of at most 256 pixels."""
    image = QImage(source)
    if image.isNull():
        raise ValueError("That file is not a picture BiasharaDesk can read.")
    image = image.scaled(MAX_SIDE, MAX_SIDE, Qt.AspectRatioMode.KeepAspectRatio,
                         Qt.TransformationMode.SmoothTransformation)
    target = folder / LOGO_NAME
    if not image.convertToFormat(QImage.Format.Format_ARGB32).save(str(target), "PNG"):
        raise ValueError("The logo could not be saved.")
    return target


def remove_logo(folder: Path) -> None:
    (folder / LOGO_NAME).unlink(missing_ok=True)


def logo_pixmap(folder: Path) -> QPixmap:
    """The shop logo, or the BiasharaDesk icon when none was chosen."""
    custom = current_logo(folder)
    pixmap = QPixmap(str(custom)) if custom else QPixmap()
    return pixmap if not pixmap.isNull() else QPixmap(str(asset_path("icon.png")))


def receipt_logo(sessions, shop: dict) -> Path | None:
    """The logo file to print on receipts, if the administrator turned that on."""
    if shop.get("logo_on_receipt") == "1":
        return current_logo(data_folder(sessions))
    return None

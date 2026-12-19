"""Storing activation keys and checking them against the clock."""
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy.orm import Session

from app.core import developer
from app.core.license import LicenseStatus, best_key, canonical, check_activation
from app.models.tables import Setting
from app.services.settings import get_last_seen, set_last_seen

KEY_FILE = "activation.key"
KEY_SETTING = "activation_key"


def stored_keys(session: Session, folder: Path) -> list[str]:
    """Keys kept in the database and in a copy next to it, so losing one is harmless."""
    keys = []
    if row := session.get(Setting, KEY_SETTING):
        keys.append(row.value)
    try:
        keys += (folder / KEY_FILE).read_text(encoding="utf-8").split()
    except OSError:
        pass
    return list(dict.fromkeys(keys))


def current_status(session: Session, folder: Path, now: datetime | None = None) -> LicenseStatus:
    """The activation state now. Also records the latest time the app was seen running."""
    now = now or datetime.now(timezone.utc)
    last_seen = get_last_seen(session)
    status = check_activation(stored_keys(session, folder), now, last_seen)
    if status.ok and (last_seen is None or now > last_seen):
        set_last_seen(session, now)
    return status


def activate(session: Session, folder: Path, text: str, now: datetime | None = None) -> LicenseStatus:
    """Accept a typed or pasted key. Keys that are wrong, foreign or expired are refused."""
    now = now or datetime.now(timezone.utc)
    try:
        new_key = canonical(text)
    except ValueError:
        return LicenseStatus(False, "That is not an activation key.",
                             contact=dict(developer.CONTACT))
    verdict = check_activation([new_key], now, None)
    if not verdict.ok:
        return verdict
    keep = best_key([new_key, *stored_keys(session, folder)])
    session.merge(Setting(key=KEY_SETTING, value=keep))
    try:
        (folder / KEY_FILE).write_text(keep, encoding="utf-8")
    except OSError:
        pass  # the database copy is enough
    return current_status(session, folder, now)

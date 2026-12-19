"""Business details shown on receipts."""
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.tables import AuditLog, Setting, User
from app.services.auth import require

DEFAULTS = {"business_name": "BiasharaDesk", "phone": "", "footer": "Thank you!",
            "logo_on_receipt": "0"}


def kenyan_phone(text: str) -> str:
    """Return +254XXXXXXXXX, or an empty string if nothing was entered."""
    digits = re.sub(r"[\s-]", "", text)
    if not digits:
        return ""
    match = re.fullmatch(r"(?:\+?254|0)([17]\d{8})", digits)
    if not match:
        raise ValueError("Enter a phone number like 0712 345 678.")
    return f"+254{match.group(1)}"


def load_settings(session: Session) -> dict[str, str]:
    saved = {row.key: row.value for row in session.scalars(select(Setting))}
    return {**DEFAULTS, **saved}


def save_settings(session: Session, actor: User, name: str, phone: str, footer: str,
                  logo_on_receipt: bool = False) -> None:
    require(actor, "manage_users")
    if not name.strip():
        raise ValueError("Enter the business name.")
    values = {"business_name": name.strip(), "phone": kenyan_phone(phone),
              "footer": footer.strip(), "logo_on_receipt": "1" if logo_on_receipt else "0"}
    for key, value in values.items():
        session.merge(Setting(key=key, value=value))
    session.add(AuditLog(user_id=actor.id, action="Changed business settings"))


def get_last_seen(session: Session):
    """The latest time the app was seen running, used to catch clock rollback."""
    from datetime import datetime
    row = session.get(Setting, "license_last_seen")
    return datetime.fromisoformat(row.value) if row else None


def set_last_seen(session: Session, when) -> None:
    session.merge(Setting(key="license_last_seen", value=when.isoformat()))

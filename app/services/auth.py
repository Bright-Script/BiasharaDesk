"""Accounts, password checks and role permissions."""
import bcrypt
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.tables import User

PERMISSIONS = {
    "administrator": {"void_sales", "view_reports", "manage_expenses", "manage_users", "manage_products", "sell",
                      "manage_backups", "manage_inventory"},
    "manager": {"void_sales", "manage_products", "manage_inventory"},
    "cashier": {"sell"},
}
MIN_PASSWORD_LENGTH = 8


def require(user: User, permission: str) -> None:
    """Raise PermissionError unless the user's role allows the action."""
    if not user.is_active or permission not in PERMISSIONS.get(user.role, set()):
        raise PermissionError(f"You are not allowed to {permission.replace('_', ' ')}.")


def create_user(session: Session, actor: User | None, username: str,
                password: str, role: str) -> User:
    """Create an account. Only the very first one needs no actor."""
    if actor is not None:
        require(actor, "manage_users")
    elif session.scalar(select(func.count(User.id))) or role != "administrator":
        raise PermissionError("An administrator must create this account.")
    if role not in PERMISSIONS or not username.strip():
        raise ValueError("A username and a valid role are required.")
    if not MIN_PASSWORD_LENGTH <= len(password.encode()) <= 72:
        raise ValueError("Password must be 8 to 72 bytes long.")
    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt())
    user = User(username=username.strip().lower(), password_hash=hashed, role=role)
    session.add(user)
    session.flush()
    return user


def authenticate(session: Session, username: str, password: str) -> User | None:
    """Return the active user matching the credentials, or None."""
    user = session.scalar(select(User).where(User.username == username.strip().lower()))
    secret = password.encode()
    if user and user.is_active and len(secret) <= 72:
        if bcrypt.checkpw(secret, user.password_hash):
            return user
    return None


def set_active(session: Session, actor: User, user_id: int, active: bool) -> None:
    """Disable or re-enable an account. Accounts are never deleted."""
    require(actor, "manage_users")
    if user_id == actor.id:
        raise ValueError("You cannot disable your own account.")
    session.get_one(User, user_id).is_active = active


def reset_password(session: Session, actor: User, user_id: int, password: str) -> None:
    require(actor, "manage_users")
    if not MIN_PASSWORD_LENGTH <= len(password.encode()) <= 72:
        raise ValueError("Password must be 8 to 72 bytes long.")
    session.get_one(User, user_id).password_hash = bcrypt.hashpw(
        password.encode(), bcrypt.gensalt())

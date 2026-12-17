"""Stock changes. Every change leaves a movement record."""
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.tables import AuditLog, InventoryMovement, Product, User
from app.services.auth import require


def _record(session: Session, actor: User, product_id: int, change: int, reason: str) -> None:
    session.add(InventoryMovement(product_id=product_id, user_id=actor.id,
                                  change_milli=change, reason=reason[:40]))


def change_stock(session: Session, actor: User, product_id: int,
                 change: int, reason: str) -> None:
    """Add (positive) or remove (negative) stock, never going below zero."""
    require(actor, "manage_inventory")
    reason = reason.strip()
    if not change or not reason:
        raise ValueError("Enter a quantity above zero and a reason.")
    result = session.execute(
        update(Product)
        .where(Product.id == product_id, Product.quantity_milli + change >= 0)
        .values(quantity_milli=Product.quantity_milli + change))
    if result.rowcount != 1:
        raise ValueError("You cannot remove more than is in stock.")
    _record(session, actor, product_id, change, reason)


def set_counted_stock(session: Session, actor: User, product_id: int,
                      counted: int, expected: int) -> None:
    """Correct stock after a physical count, unless it changed in the meantime."""
    require(actor, "manage_inventory")
    if counted < 0:
        raise ValueError("A count cannot be negative.")
    result = session.execute(
        update(Product)
        .where(Product.id == product_id, Product.quantity_milli == expected)
        .values(quantity_milli=counted))
    if result.rowcount != 1:
        raise ValueError("Stock changed while you were counting. Refresh and try again.")
    if counted != expected:
        _record(session, actor, product_id, counted - expected, "stock count")


def set_minimum(session: Session, actor: User, product_id: int, minimum: int) -> None:
    require(actor, "manage_inventory")
    if minimum < 0:
        raise ValueError("The minimum cannot be negative.")
    product = session.get_one(Product, product_id)
    product.minimum_milli = minimum
    session.add(AuditLog(user_id=actor.id, action=f"Set minimum stock for {product.code}"))


def history(session: Session, product_id: int, limit: int = 100) -> list:
    """Newest movements first, as (movement, username) rows."""
    return session.execute(
        select(InventoryMovement, User.username)
        .join(User, User.id == InventoryMovement.user_id)
        .where(InventoryMovement.product_id == product_id)
        .order_by(InventoryMovement.id.desc()).limit(limit)).all()

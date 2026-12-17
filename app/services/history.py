"""Looking up past sales and reversing them."""
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.tables import (AuditLog, InventoryMovement, Payment, Product,
                               Sale, SaleItem, User, utc_now)
from app.services.auth import require


def list_sales(session: Session, actor: User, receipt: str = "") -> list[Sale]:
    """Latest 200 sales, or one receipt. Cashiers see only their own."""
    query = select(Sale).order_by(Sale.id.desc()).limit(200)
    if actor.role == "cashier":
        query = query.where(Sale.user_id == actor.id)
    number = receipt.strip().lstrip("#")
    if number:
        query = query.where(Sale.id == (int(number) if number.isdecimal() else 0))
    return list(session.scalars(query))


def sale_details(session: Session, sale_id: int) -> tuple[list[SaleItem], dict[str, int]]:
    items = list(session.scalars(select(SaleItem).where(SaleItem.sale_id == sale_id)))
    payments = session.scalars(select(Payment).where(Payment.sale_id == sale_id))
    return items, {p.method: p.amount_cents for p in payments}


def void_sale(session: Session, actor: User, sale_id: int, reason: str) -> None:
    """Reverse a whole sale: restore stock and remove it from the figures."""
    require(actor, "void_sales")
    reason = reason.strip()[:100]
    if not reason:
        raise ValueError("Give a reason for reversing the sale.")
    changed = session.execute(
        update(Sale).where(Sale.id == sale_id, Sale.voided_at.is_(None))
        .values(voided_at=utc_now(), void_reason=reason))
    if changed.rowcount != 1:
        raise ValueError("This sale was already reversed or does not exist.")
    items, _ = sale_details(session, sale_id)
    for item in items:
        session.execute(update(Product).where(Product.id == item.product_id)
                        .values(quantity_milli=Product.quantity_milli + item.quantity_milli))
        session.add(InventoryMovement(
            product_id=item.product_id, user_id=actor.id,
            change_milli=item.quantity_milli, reason=f"reversed sale {sale_id}"))
    # Free the M-Pesa code so a corrected sale can use it, keeping the old record.
    for payment in session.scalars(select(Payment).where(
            Payment.sale_id == sale_id, Payment.reference.is_not(None))):
        payment.reference = f"{payment.reference}-V{sale_id}"
    session.add(AuditLog(user_id=actor.id, action=f"Reversed sale {sale_id}: {reason}"[:200]))

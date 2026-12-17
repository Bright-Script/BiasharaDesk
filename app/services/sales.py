"""Checkout: one transaction for the sale, payments and stock."""
from datetime import timedelta, timezone

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.tables import (InventoryMovement, Payment, Product, Sale,
                               SaleItem, User)
from app.services.auth import require

NAIROBI = timezone(timedelta(hours=3))  # Kenya has no daylight saving


def line_total(price_cents: int, quantity_milli: int) -> int:
    """Price times quantity, rounded half up to the nearest cent."""
    return (price_cents * quantity_milli + 500) // 1000


def checkout(session: Session, actor: User, token: str, cart: dict[int, int],
             cash: int = 0, mpesa: int = 0, reference: str = "") -> Sale:
    """Sell `cart` ({product_id: quantity_milli}). Repeating a token is harmless."""
    require(actor, "sell")
    if existing := session.scalar(select(Sale).where(Sale.token == token)):
        return existing
    if not cart or min(cart.values()) <= 0 or min(cash, mpesa) < 0:
        raise ValueError("Add items and enter valid amounts.")
    reference = reference.strip().upper()
    if mpesa and not reference:
        raise ValueError("Enter the M-Pesa transaction code.")
    if reference and session.scalar(
            select(Payment.id).where(Payment.reference == reference)):
        raise ValueError("That M-Pesa code has already been used.")
    lines = []
    for product_id, quantity in cart.items():
        product = session.get_one(Product, product_id)
        taken = session.execute(
            update(Product)
            .where(Product.id == product_id, ~Product.is_archived,
                   Product.quantity_milli >= quantity)
            .values(quantity_milli=Product.quantity_milli - quantity))
        if taken.rowcount != 1:
            raise ValueError(f"Not enough stock of {product.name}.")
        lines.append(SaleItem(
            product_id=product_id, name=product.name, quantity_milli=quantity,
            price_cents=product.price_cents, cost_cents=product.cost_cents,
            total_cents=line_total(product.price_cents, quantity)))
    total = sum(line.total_cents for line in lines)
    if mpesa > total:
        raise ValueError("M-Pesa amount is more than the total.")
    if cash + mpesa < total:
        raise ValueError("Payment is less than the total.")
    if cash and mpesa == total:
        raise ValueError("M-Pesa already covers the total. Clear the cash amount.")
    sale = Sale(token=token, user_id=actor.id, total_cents=total,
                change_cents=cash + mpesa - total)
    session.add(sale)
    session.flush()
    for line in lines:
        line.sale_id = sale.id
        session.add(line)
        session.add(InventoryMovement(
            product_id=line.product_id, user_id=actor.id,
            change_milli=-line.quantity_milli, reason=f"sale {sale.id}"))
    for method, amount, code in (("cash", total - mpesa, None),
                                 ("mpesa", mpesa, reference)):
        if amount:
            session.add(Payment(sale_id=sale.id, method=method,
                                amount_cents=amount, reference=code))
    return sale

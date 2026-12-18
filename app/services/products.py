"""Product registration with traceable opening stock."""
from decimal import Decimal, InvalidOperation

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.tables import AuditLog, InventoryMovement, Product, User
from app.services.auth import require


def to_units(value: str, places: int) -> int:
    """Convert text such as '12.50' to an integer, rejecting extra decimals."""
    try:
        scaled = Decimal(value.strip()).scaleb(places)
    except InvalidOperation:
        raise ValueError(f"Enter a number, not: {value!r}") from None
    if not scaled.is_finite() or scaled < 0 or scaled != int(scaled):
        raise ValueError(f"Invalid amount: {value}")
    return int(scaled)


def next_code(session: Session) -> str:
    """The next free product code: P00001, P00002, and so on."""
    number = (session.scalar(select(func.max(Product.id))) or 0) + 1
    while session.scalar(select(Product.id).where(Product.code == f"P{number:05d}")):
        number += 1
    return f"P{number:05d}"


def create_product(session: Session, actor: User, *, name: str, code: str = "",
                   cost: str, price: str, opening_stock: str = "0",
                   barcode: str | None = None) -> Product:
    """Add a product. The caller's transaction commits all records together."""
    require(actor, "manage_products")
    if not name.strip():
        raise ValueError("Product name is required.")
    product = Product(
        code=code.strip() or next_code(session), name=name.strip(), barcode=barcode or None,
        cost_cents=to_units(cost, 2), price_cents=to_units(price, 2),
        quantity_milli=to_units(opening_stock, 3),
    )
    session.add(product)
    session.flush()
    if product.quantity_milli:
        session.add(InventoryMovement(
            product_id=product.id, user_id=actor.id,
            change_milli=product.quantity_milli, reason="opening stock"))
    session.add(AuditLog(user_id=actor.id, action=f"Created product {product.code}"))
    return product


def search_products(session: Session, text: str = "") -> list[Product]:
    """Active products whose name, code or barcode contains the text."""
    query = select(Product).where(~Product.is_archived).order_by(Product.name)
    if text.strip():
        term = text.strip()
        query = query.where(or_(*(
            column.icontains(term, autoescape=True)
            for column in (Product.name, Product.code, Product.barcode))))
    return list(session.scalars(query))


def update_product(session: Session, actor: User, product_id: int, *, code: str,
                   name: str, cost: str, price: str,
                   barcode: str | None = None) -> None:
    """Edit details. Stock changes only through inventory movements."""
    require(actor, "manage_products")
    if not code.strip() or not name.strip():
        raise ValueError("Product code and name are required.")
    product = session.get_one(Product, product_id)
    product.code, product.name = code.strip(), name.strip()
    product.barcode = barcode or None
    product.cost_cents, product.price_cents = to_units(cost, 2), to_units(price, 2)
    session.add(AuditLog(user_id=actor.id, action=f"Edited product {product.code}"))


def archive_product(session: Session, actor: User, product_id: int) -> None:
    """Hide a product while keeping its history."""
    require(actor, "manage_products")
    product = session.get_one(Product, product_id)
    product.is_archived = True
    session.add(AuditLog(user_id=actor.id, action=f"Archived product {product.code}"))

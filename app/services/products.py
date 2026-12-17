"""Product registration with traceable opening stock."""
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.tables import AuditLog, InventoryMovement, Product, User
from app.services.auth import require


def to_units(value: str, places: int) -> int:
    """Convert text such as '12.50' to an integer, rejecting extra decimals."""
    scaled = Decimal(value).scaleb(places)
    if not scaled.is_finite() or scaled < 0 or scaled != int(scaled):
        raise ValueError(f"Invalid amount: {value}")
    return int(scaled)


def create_product(session: Session, actor: User, *, code: str, name: str,
                   cost: str, price: str, opening_stock: str = "0",
                   barcode: str | None = None) -> Product:
    """Add a product. The caller's transaction commits all records together."""
    require(actor, "manage_products")
    if not code.strip() or not name.strip():
        raise ValueError("Product code and name are required.")
    product = Product(
        code=code.strip(), name=name.strip(), barcode=barcode or None,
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

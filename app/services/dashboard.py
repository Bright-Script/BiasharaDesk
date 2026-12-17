"""Figures for the dashboard, all calculated from database records."""
from datetime import date, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.tables import Sale, User
from app.services.products import search_products
from app.services.reports import build_report
from app.services.sales import NAIROBI, line_total


def build_dashboard(session: Session, actor: User, today: date) -> dict:
    """Amounts are in cents. Inventory value is at cost price."""
    days = [today - timedelta(days=back) for back in range(6, -1, -1)]
    reports = [build_report(session, actor, day, day) for day in days]
    month = build_report(session, actor, today.replace(day=1), today)
    stock = search_products(session)
    recent = session.scalars(select(Sale).where(Sale.voided_at.is_(None)).order_by(Sale.id.desc()).limit(8))
    return {
        "today": dict(reports[-1]["summary"]),
        "week": [(day, dict(r["summary"])["Sales"]) for day, r in zip(days, reports)],
        "top": month["products"][:5],
        "stock_value": sum(line_total(p.cost_cents, p.quantity_milli) for p in stock),
        "product_count": len(stock),
        "low": [(p.name, p.quantity_milli) for p in stock
                if p.quantity_milli <= p.minimum_milli],
        "recent": [(s.id, s.created_at.replace(tzinfo=timezone.utc).astimezone(NAIROBI),
                    s.total_cents) for s in recent],
    }

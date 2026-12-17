"""Profit and sales figures for a period of Nairobi calendar days."""
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.tables import Payment, Sale, SaleItem, User
from app.services.auth import require
from app.services.expenses import list_expenses
from app.services.sales import NAIROBI, line_total


def _utc(day: date) -> datetime:
    """Start of a Nairobi day, as the naive UTC value the database holds."""
    start = datetime.combine(day, time.min, NAIROBI)
    return start.astimezone(timezone.utc).replace(tzinfo=None)


def build_report(session: Session, actor: User, start: date, end: date) -> dict:
    """All amounts are in cents. Gross profit is sales minus cost of goods sold."""
    require(actor, "view_reports")
    if start > end:
        raise ValueError("The From date is after the To date.")
    during = (Sale.voided_at.is_(None), Sale.created_at >= _utc(start),
              Sale.created_at < _utc(end + timedelta(days=1)))
    count, revenue = session.execute(select(
        func.count(Sale.id), func.coalesce(func.sum(Sale.total_cents), 0)
    ).where(*during)).one()
    products: dict[int, list] = {}
    for item in session.scalars(select(SaleItem).join(Sale).where(*during)):
        row = products.setdefault(item.product_id, [item.name, 0, 0, 0])
        row[1] += item.quantity_milli
        row[2] += item.total_cents
        row[3] += item.total_cents - line_total(item.cost_cents, item.quantity_milli)
    gross = sum(row[3] for row in products.values())
    expenses: dict[str, int] = {}
    for expense in list_expenses(session, start, end):
        expenses[expense.category] = expenses.get(expense.category, 0) + expense.amount_cents
    payments = dict(session.execute(
        select(Payment.method, func.sum(Payment.amount_cents))
        .join(Sale).where(*during).group_by(Payment.method)).all())
    spent = sum(expenses.values())
    return {
        "start": start, "end": end,
        "summary": [("Number of sales", count), ("Sales", revenue),
                    ("Cost of goods sold", revenue - gross), ("Gross profit", gross),
                    ("Expenses", spent), ("Net profit", gross - spent),
                    ("Paid by cash", payments.get("cash", 0)),
                    ("Paid by M-Pesa", payments.get("mpesa", 0))],
        "products": sorted(products.values(), key=lambda row: -row[2]),
        "expenses": sorted(expenses.items()),
    }


def export_excel(report: dict, path: Path) -> None:
    book = Workbook()

    def fill(sheet, rows) -> None:
        for row in rows:
            sheet.append(row)
        for cells in sheet.iter_rows():
            for cell in cells:
                if isinstance(cell.value, str):
                    cell.data_type = "s"  # names are text, never formulas
                elif isinstance(cell.value, Decimal):
                    cell.number_format = "#,##0.00"
        for cell in sheet[1]:
            cell.font = Font(bold=True)
        sheet.column_dimensions["A"].width = 32
        for letter in "BCD":
            sheet.column_dimensions[letter].width = 18

    def ksh(cents: int) -> Decimal:
        return Decimal(cents) / 100

    summary = book.active
    summary.title = "Summary"
    fill(summary, [("Period", f"{report['start']:%d/%m/%Y} - {report['end']:%d/%m/%Y}")]
         + [(label, value if label == "Number of sales" else ksh(value))
            for label, value in report["summary"]])
    fill(book.create_sheet("Products"), [("Product", "Quantity", "Sales", "Gross profit")]
         + [(name, Decimal(qty) / 1000, ksh(sales), ksh(profit))
            for name, qty, sales, profit in report["products"]])
    fill(book.create_sheet("Expenses"), [("Category", "Amount")]
         + [(name, ksh(amount)) for name, amount in report["expenses"]])
    book.save(path)

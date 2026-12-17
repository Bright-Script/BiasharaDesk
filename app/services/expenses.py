"""Recording, listing and voiding business expenses."""
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.tables import AuditLog, Expense, User
from app.services.auth import require

CATEGORIES = ("Rent", "Salaries", "Electricity", "Water", "Transport",
              "Internet and airtime", "Licences", "Repairs", "Other")
METHODS = ("Cash", "M-Pesa", "Bank")


def add_expense(session: Session, actor: User, spent_on: date, category: str,
                description: str, amount_cents: int, method: str) -> Expense:
    require(actor, "manage_expenses")
    if amount_cents <= 0:
        raise ValueError("The amount must be above zero.")
    if not category.strip() or method not in METHODS:
        raise ValueError("Choose a category and a payment method.")
    expense = Expense(spent_on=spent_on, category=category.strip(),
                      description=description.strip(), amount_cents=amount_cents,
                      method=method, user_id=actor.id)
    session.add(expense)
    session.add(AuditLog(user_id=actor.id,
                         action=f"Recorded {category.strip()} expense of {amount_cents} cents"))
    return expense


def list_expenses(session: Session, start: date, end: date) -> list[Expense]:
    """Expenses between two dates inclusive, newest first, without voided ones."""
    return list(session.scalars(
        select(Expense).where(Expense.spent_on.between(start, end), ~Expense.is_void)
        .order_by(Expense.spent_on.desc(), Expense.id.desc())))


def void_expense(session: Session, actor: User, expense_id: int) -> None:
    require(actor, "manage_expenses")
    session.get_one(Expense, expense_id).is_void = True
    session.add(AuditLog(user_id=actor.id, action=f"Voided expense {expense_id}"))

from datetime import date, datetime

from openpyxl import load_workbook

from app.database.connection import build_engine, session_factory, upgrade_database
from app.services.auth import create_user
from app.services.expenses import add_expense
from app.services.products import create_product
from app.services.reports import export_excel
from app.services.sales import checkout
from app.ui.reports import ReportsPage


def test_profit_dates_and_export(qtbot, tmp_path):
    path = tmp_path / "r.sqlite3"
    upgrade_database(path)
    db = session_factory(build_engine(path))
    with db.begin() as s:
        user = create_user(s, None, "owner", "secret-pass", "administrator")
        key = create_product(s, user, code="A", name="=Oil", cost="40",
                             price="60", opening_stock="5").id
        sale = checkout(s, user, "t", {key: 2000}, cash=12000)
        sale.created_at = datetime(2026, 11, 30, 22, 30)  # 1 December in Nairobi
        add_expense(s, user, date(2026, 12, 1), "Rent", "", 10000, "Cash")
    page = ReportsPage(db, user)
    qtbot.addWidget(page)
    page.end.setDate(date(2026, 12, 31))
    page.start.setDate(date(2026, 12, 1))
    figures = dict(page.report["summary"])
    assert (figures["Sales"], figures["Gross profit"], figures["Net profit"]) == (
        12000, 4000, -6000)
    export_excel(page.report, tmp_path / "out.xlsx")
    book = load_workbook(tmp_path / "out.xlsx")
    assert book["Summary"]["B7"].value == -60
    assert book["Products"]["A2"].data_type == "s"

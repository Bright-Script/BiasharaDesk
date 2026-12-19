"""Period report with Excel export."""
from pathlib import Path

from PySide6.QtCore import QDate
from PySide6.QtWidgets import (QAbstractItemView, QFileDialog, QHBoxLayout,
                               QHeaderView, QLabel, QMessageBox, QPushButton,
                               QTableWidget, QTableWidgetItem, QVBoxLayout,
                               QWidget)

from app.services import reports as service
from app.ui.expenses import date_box
from app.ui.pos import quantity_text
from app.ui.products import money


def make_table(headers: list[str]) -> QTableWidget:
    table = QTableWidget(0, len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    header = table.horizontalHeader()
    header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
    for column in range(1, len(headers)):
        header.setSectionResizeMode(column, QHeaderView.ResizeMode.ResizeToContents)
    return table


def fill(table: QTableWidget, rows: list[tuple]) -> None:
    table.setRowCount(len(rows))
    for row, cells in enumerate(rows):
        for column, value in enumerate(cells):
            table.setItem(row, column, QTableWidgetItem(value))


class ReportsPage(QWidget):
    def __init__(self, sessions, user) -> None:
        super().__init__()
        self.sessions, self.user, self.report = sessions, user, None
        today = QDate.currentDate()
        self.start = date_box(QDate(today.year(), today.month(), 1))
        self.end = date_box(today)
        bar = QHBoxLayout()
        for label, box in (("From", self.start), ("To", self.end)):
            bar.addWidget(QLabel(label))
            bar.addWidget(box)
            box.dateChanged.connect(self.refresh)
        bar.addStretch()
        self.export_button = QPushButton("Export to Excel…")
        self.export_button.clicked.connect(self.export)
        bar.addWidget(self.export_button)
        self.summary = make_table(["Figure", "Value"])
        self.products = make_table(["Product", "Quantity", "Sales", "Gross profit"])
        layout = QVBoxLayout(self)
        layout.addLayout(bar)
        layout.addWidget(self.summary, 2)
        layout.addWidget(self.products, 3)
        self.refresh()

    def refresh(self) -> None:
        try:
            with self.sessions() as session:
                self.report = service.build_report(
                    session, self.user, self.start.date().toPython(),
                    self.end.date().toPython())
        except ValueError:
            self.report = None  # From is after To while the user is still choosing
        self.export_button.setEnabled(self.report is not None)
        report = self.report or {"summary": [], "products": []}
        fill(self.summary, [(label, str(v) if label == "Number of sales" else money_signed(v))
                            for label, v in report["summary"]])
        fill(self.products, [(name, quantity_text(qty), money(sales), money_signed(profit))
                             for name, qty, sales, profit in report["products"]])

    def export(self) -> None:
        name, _ = QFileDialog.getSaveFileName(
            self, "Export report", "biasharadesk-report.xlsx", "Excel (*.xlsx)")
        if not name:
            return
        path = Path(name).with_suffix(".xlsx")
        try:
            service.export_excel(self.report, path)
        except OSError as problem:
            QMessageBox.warning(self, "Not exported", str(problem))
        else:
            QMessageBox.information(self, "Exported", f"Saved {path}")


def money_signed(cents: int) -> str:
    """Losses are shown with a minus sign."""
    return f"-{money(-cents)}" if cents < 0 else money(cents)

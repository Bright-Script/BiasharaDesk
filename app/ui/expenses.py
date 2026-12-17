"""Add expenses and see the total for a period."""
from PySide6.QtCore import QDate
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QDateEdit,
                               QFormLayout, QHBoxLayout, QHeaderView, QLabel,
                               QLineEdit, QMessageBox, QPushButton,
                               QTableWidget, QTableWidgetItem, QVBoxLayout,
                               QWidget)

from app.services import expenses as service
from app.services.products import to_units
from app.ui.products import money


def date_box(value: QDate) -> QDateEdit:
    box = QDateEdit(value, calendarPopup=True)
    box.setDisplayFormat("dd/MM/yyyy")
    return box


class ExpensesPage(QWidget):
    def __init__(self, sessions, user) -> None:
        super().__init__()
        self.sessions, self.user, self.rows = sessions, user, []
        today = QDate.currentDate()
        self.spent_on = date_box(today)
        self.category, self.method = QComboBox(editable=True), QComboBox()
        self.category.addItems(service.CATEGORIES)
        self.method.addItems(service.METHODS)
        self.description, self.amount = QLineEdit(), QLineEdit()
        form = QFormLayout()
        for label, box in (("Date", self.spent_on), ("Category", self.category),
                           ("Description", self.description),
                           ("Amount (KSh)", self.amount), ("Paid by", self.method)):
            form.addRow(label, box)
        add, void = QPushButton("Add expense"), QPushButton("Void selected")
        add.clicked.connect(self.add)
        void.clicked.connect(self.void)
        self.start = date_box(QDate(today.year(), today.month(), 1))
        self.end = date_box(today)
        period = QHBoxLayout()
        for label, box in (("From", self.start), ("To", self.end)):
            period.addWidget(QLabel(label))
            period.addWidget(box)
            box.dateChanged.connect(self.refresh)
        period.addStretch()
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(
            ["Date", "Category", "Description", "Paid by", "Amount"])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.total = QLabel()
        self.total.setStyleSheet("font-size: 20px; font-weight: bold")
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(add)
        layout.addLayout(period)
        layout.addWidget(self.table)
        layout.addWidget(self.total)
        layout.addWidget(void)
        self.refresh()

    def refresh(self) -> None:
        with self.sessions() as session:
            self.rows = service.list_expenses(
                session, self.start.date().toPython(), self.end.date().toPython())
        self.table.clearSelection()
        self.table.setRowCount(len(self.rows))
        for row, e in enumerate(self.rows):
            cells = (f"{e.spent_on:%d/%m/%Y}", e.category, e.description,
                     e.method, money(e.amount_cents))
            for column, value in enumerate(cells):
                self.table.setItem(row, column, QTableWidgetItem(value))
        self.total.setText(f"Total: {money(sum(e.amount_cents for e in self.rows))}")

    def add(self) -> None:
        try:
            with self.sessions.begin() as session:
                service.add_expense(
                    session, self.user, self.spent_on.date().toPython(),
                    self.category.currentText(), self.description.text(),
                    to_units(self.amount.text(), 2), self.method.currentText())
        except (ValueError, PermissionError) as problem:
            QMessageBox.warning(self, "Not saved", str(problem))
            return
        self.amount.clear()
        self.description.clear()
        self.refresh()

    def void(self) -> None:
        chosen = self.table.selectionModel().selectedRows()
        if not chosen:
            return
        expense = self.rows[chosen[0].row()]
        answer = QMessageBox.question(
            self, "Void expense", f"Void {expense.category} {money(expense.amount_cents)}?")
        if answer == QMessageBox.StandardButton.Yes:
            with self.sessions.begin() as session:
                service.void_expense(session, self.user, expense.id)
            self.refresh()

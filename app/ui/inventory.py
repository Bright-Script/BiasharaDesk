"""Receive, remove and count stock; see low stock and history."""
from datetime import timezone

from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QHBoxLayout,
                               QHeaderView, QInputDialog, QLineEdit, QMessageBox,
                               QPushButton, QTableWidget, QTableWidgetItem,
                               QVBoxLayout, QWidget)
from sqlalchemy.exc import SQLAlchemyError

from app.services import inventory as service
from app.services.products import search_products, to_units
from app.services.sales import NAIROBI
from app.ui.pos import quantity_text


class InventoryPage(QWidget):
    def __init__(self, sessions, user) -> None:
        super().__init__()
        self.sessions, self.user, self.rows = sessions, user, []
        self.search = QLineEdit(placeholderText="Search name, code or barcode")
        self.search.textChanged.connect(self.refresh)
        self.low_only = QCheckBox("Low stock only")
        self.low_only.toggled.connect(self.refresh)
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Code", "Name", "Stock", "Minimum"])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        top, bottom = QHBoxLayout(), QHBoxLayout()
        top.addWidget(self.search)
        top.addWidget(self.low_only)
        for label, action in (("Stock in", lambda: self.move(1)),
                              ("Stock out", lambda: self.move(-1)),
                              ("Stock count", self.count),
                              ("Set minimum", self.minimum),
                              ("History", self.show_history)):
            button = QPushButton(label)
            button.clicked.connect(lambda _=False, run=action: run())
            bottom.addWidget(button)
        layout = QVBoxLayout(self)
        layout.addLayout(top)
        layout.addWidget(self.table)
        layout.addLayout(bottom)
        self.refresh()

    def refresh(self) -> None:
        with self.sessions() as session:
            rows = search_products(session, self.search.text())
        if self.low_only.isChecked():
            rows = [p for p in rows if p.quantity_milli <= p.minimum_milli]
        self.rows = rows
        self.table.clearSelection()
        self.table.setRowCount(len(rows))
        for row, p in enumerate(rows):
            cells = (p.code, p.name, quantity_text(p.quantity_milli),
                     quantity_text(p.minimum_milli))
            for column, value in enumerate(cells):
                item = QTableWidgetItem(value)
                if p.quantity_milli <= p.minimum_milli:
                    item.setForeground(QBrush(QColor("#d9480f")))
                self.table.setItem(row, column, item)

    def selected(self):
        chosen = self.table.selectionModel().selectedRows()
        if chosen:
            return self.rows[chosen[0].row()]
        QMessageBox.information(self, "Inventory", "Select a product first.")
        return None

    def ask(self, title: str, label: str) -> str | None:
        value, ok = QInputDialog.getText(self, title, label)
        return value if ok else None

    def save(self, work) -> None:
        try:
            with self.sessions.begin() as session:
                work(session)
        except (ValueError, PermissionError) as problem:
            QMessageBox.warning(self, "Not saved", str(problem))
        except SQLAlchemyError:
            QMessageBox.warning(self, "Not saved", "Database error. Try again.")
        self.refresh()

    def move(self, sign: int) -> None:
        if not (p := self.selected()):
            return
        title = "Stock in" if sign > 0 else "Stock out"
        if (quantity := self.ask(title, f"Quantity of {p.name}")) is None:
            return
        hint = "Reason (e.g. new delivery)" if sign > 0 else "Reason (e.g. damaged)"
        if (reason := self.ask(title, hint)) is None:
            return
        self.save(lambda s: service.change_stock(
            s, self.user, p.id, sign * to_units(quantity, 3), reason))

    def count(self) -> None:
        if (p := self.selected()) and (
                value := self.ask("Stock count", f"Counted {p.name}")) is not None:
            self.save(lambda s: service.set_counted_stock(
                s, self.user, p.id, to_units(value, 3), p.quantity_milli))

    def minimum(self) -> None:
        if (p := self.selected()) and (
                value := self.ask("Minimum stock", f"Warn when {p.name} reaches")) is not None:
            self.save(lambda s: service.set_minimum(s, self.user, p.id, to_units(value, 3)))

    def show_history(self) -> None:
        if not (p := self.selected()):
            return
        with self.sessions() as session:
            rows = service.history(session, p.id)
        lines = []
        for m, name in rows:
            when = m.created_at.replace(tzinfo=timezone.utc).astimezone(NAIROBI)
            sign = "+" if m.change_milli > 0 else "-"
            lines.append(f"{when:%d/%m/%Y %H:%M}  {sign}{quantity_text(abs(m.change_milli))}"
                         f"  {m.reason}  ({name})")
        box = QMessageBox(self)
        box.setWindowTitle(f"History: {p.name}")
        box.setText("\n".join(lines[:20]) or "No movements yet.")
        if len(lines) > 20:
            box.setDetailedText("\n".join(lines))
        box.exec()

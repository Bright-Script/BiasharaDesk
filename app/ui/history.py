"""Find, reprint and reverse past sales."""
from datetime import timezone

from PySide6.QtWidgets import (QAbstractItemView, QHBoxLayout, QInputDialog,
                               QLineEdit, QMessageBox, QPushButton,
                               QVBoxLayout, QWidget)

from app.services import history as service
from app.services.auth import PERMISSIONS
from app.services.sales import NAIROBI
from app.services.settings import load_settings
from app.ui.branding import receipt_logo
from app.ui.pos import show_receipt
from app.ui.products import money
from app.ui.reports import fill, make_table


class HistoryPage(QWidget):
    def __init__(self, sessions, user) -> None:
        super().__init__()
        self.sessions, self.user, self.sales = sessions, user, []
        self.search = QLineEdit(placeholderText="Receipt number")
        self.search.textChanged.connect(self.refresh)
        self.table = make_table(["Date", "Receipt", "Total", "Status"])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        buttons = QHBoxLayout()
        actions = [("View / print receipt", self.reprint)]
        if "void_sales" in PERMISSIONS[user.role]:
            actions.append(("Reverse sale", self.void))
        for label, action in actions:
            button = QPushButton(label)
            button.clicked.connect(lambda _=False, run=action: run())
            buttons.addWidget(button)
        layout = QVBoxLayout(self)
        layout.addWidget(self.search)
        layout.addWidget(self.table)
        layout.addLayout(buttons)
        self.refresh()

    def refresh(self) -> None:
        with self.sessions() as session:
            self.sales = service.list_sales(session, self.user, self.search.text())
        rows = []
        for sale in self.sales:
            when = sale.created_at.replace(tzinfo=timezone.utc).astimezone(NAIROBI)
            status = f"Reversed: {sale.void_reason}" if sale.voided_at else "Completed"
            rows.append((f"{when:%d/%m/%Y %H:%M}", f"#{sale.id}",
                         money(sale.total_cents), status))
        self.table.clearSelection()
        fill(self.table, rows)

    def selected(self):
        rows = self.table.selectionModel().selectedRows()
        return self.sales[rows[0].row()] if rows else None

    def reprint(self) -> None:
        if not (sale := self.selected()):
            return
        with self.sessions() as session:
            items, paid = service.sale_details(session, sale.id)
            shop = load_settings(session)
        note = "REVERSED" if sale.voided_at else "COPY"
        text = (f"Cash received {money(paid.get('cash', 0) + sale.change_cents)}   "
                f"M-Pesa {money(paid.get('mpesa', 0))}\n*** {note} ***")
        shop["logo"] = receipt_logo(self.sessions, shop)
        show_receipt(self, sale, items, text, shop)

    def void(self) -> None:
        if not (sale := self.selected()):
            return
        reason, ok = QInputDialog.getText(
            self, "Reverse sale",
            f"Reason for reversing receipt #{sale.id} ({money(sale.total_cents)}).\n"
            "Stock will be put back. Refund the customer yourself.")
        if not ok:
            return
        try:
            with self.sessions.begin() as session:
                service.void_sale(session, self.user, sale.id, reason)
        except (ValueError, PermissionError) as problem:
            QMessageBox.warning(self, "Not reversed", str(problem))
        self.refresh()

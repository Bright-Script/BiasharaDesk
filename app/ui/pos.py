"""Point of sale: scan or search, take payment, show the receipt."""
from datetime import timezone
from uuid import uuid4

from PySide6.QtCore import Qt
from PySide6.QtPrintSupport import QPrintDialog, QPrinter
from PySide6.QtGui import (QFontDatabase, QTextCursor, QTextDocument,
                           QTextImageFormat)
from PySide6.QtWidgets import (QAbstractItemView, QDialog, QFormLayout,
                               QHBoxLayout, QHeaderView, QInputDialog,
                               QLabel, QLineEdit, QListWidget, QListWidgetItem,
                               QMessageBox, QPushButton, QTextEdit,
                               QTableWidget, QTableWidgetItem, QVBoxLayout,
                               QWidget)
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.models.tables import SaleItem
from app.services.products import search_products, to_units
from app.services.settings import load_settings
from app.services.sales import NAIROBI, checkout, line_total
from app.ui.branding import receipt_logo
from app.ui.products import money


def quantity_text(milli: int) -> str:
    return f"{milli / 1000:.3f}".rstrip("0").rstrip(".")


def show_receipt(parent, sale, items, paid, shop) -> None:
    """Preview the receipt. Printing never affects the saved sale."""
    when = sale.created_at.replace(tzinfo=timezone.utc).astimezone(NAIROBI)
    lines = [shop["business_name"], shop["phone"], f"Receipt #{sale.id}   {when:%d/%m/%Y %H:%M}", ""]
    for item in items:
        lines += [item.name, f"  {quantity_text(item.quantity_milli)} x "
                  f"{money(item.price_cents)} = {money(item.total_cents)}"]
    lines += ["", f"TOTAL  {money(sale.total_cents)}", paid,
              f"Change {money(sale.change_cents)}", "", shop["footer"]]
    dialog = QDialog(parent)
    dialog.setWindowTitle("Receipt")
    dialog.resize(360, 460)
    doc = QTextDocument()
    doc.setDefaultFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
    doc.setPlainText("\n".join(lines))
    if shop.get("logo"):
        picture = QTextImageFormat()
        picture.setName(str(shop["logo"]))
        picture.setWidth(120)
        top = QTextCursor(doc)
        top.insertImage(picture)
        top.insertBlock()
    text = QTextEdit(readOnly=True)
    text.setDocument(doc)
    button = QPushButton("Print")

    def print_receipt() -> None:
        printer = QPrinter()
        if QPrintDialog(printer, dialog).exec():
            doc.print_(printer)

    button.clicked.connect(print_receipt)
    layout = QVBoxLayout(dialog)
    layout.addWidget(text)
    layout.addWidget(button)
    dialog.exec()


class PosPage(QWidget):
    def __init__(self, sessions, user) -> None:
        super().__init__()
        self.sessions, self.user = sessions, user
        self.cart, self.products, self.token = {}, {}, str(uuid4())
        self.scan = QLineEdit(placeholderText="Scan a barcode, or type a product name")
        self.scan.returnPressed.connect(self.find)
        self.scan.textEdited.connect(self.suggest)
        self.suggestions = QListWidget()
        self.suggestions.setMaximumHeight(160)
        self.suggestions.itemClicked.connect(
            lambda item: self.add_product(item.data(Qt.ItemDataRole.UserRole)))
        self.suggestions.hide()
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Item", "Qty", "Price", "Total"])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.total = QLabel()
        self.total.setStyleSheet("font-size: 26px; font-weight: bold")
        self.cash, self.mpesa, self.reference = QLineEdit(), QLineEdit(), QLineEdit()
        layout = QVBoxLayout(self)
        search_row = QHBoxLayout()
        search_row.addWidget(self.scan)
        add = QPushButton("Add", autoDefault=False)
        add.clicked.connect(self.find)
        search_row.addWidget(add)
        layout.addLayout(search_row)
        layout.addWidget(self.suggestions)
        layout.addWidget(self.table)
        layout.addWidget(self.total)
        form = QFormLayout()
        form.addRow("Cash received", self.cash)
        form.addRow("M-Pesa amount", self.mpesa)
        form.addRow("M-Pesa code", self.reference)
        layout.addLayout(form)
        for label, action in (("Change quantity", self.set_quantity),
                              ("Remove item", self.remove),
                              ("Complete sale (F12)", self.pay)):
            button = QPushButton(label, autoDefault=False)
            button.clicked.connect(action)
            layout.addWidget(button)
        button.setShortcut("F12")
        self.redraw()

    def find(self) -> None:
        term = self.scan.text().strip()
        if not term:
            return
        with self.sessions() as session:
            found = search_products(session, term)
        exact = [p for p in found if term.lower() in
                 (p.code.lower(), (p.barcode or "").lower())]
        found = exact or found
        if not found:
            QMessageBox.warning(self, "Not found", f"No product matches {term}.")
            return
        product = found[0]
        if len(found) > 1:
            names = [f"{p.name} ({p.code})" for p in found]
            name, ok = QInputDialog.getItem(self, "Choose", "Product", names, 0, False)
            if not ok:
                return
            product = found[names.index(name)]
        self.add_product(product)

    def suggest(self, text: str) -> None:
        """List up to eight matches while the cashier types."""
        found = []
        if text.strip():
            with self.sessions() as session:
                found = search_products(session, text)[:8]
        self.suggestions.clear()
        for p in found:
            item = QListWidgetItem(f"{p.name} ({p.code})   {money(p.price_cents)}"
                                   f"   in stock: {quantity_text(p.quantity_milli)}")
            item.setData(Qt.ItemDataRole.UserRole, p)
            self.suggestions.addItem(item)
        self.suggestions.setVisible(bool(found))

    def add_product(self, product) -> None:
        self.products[product.id] = product
        self.cart[product.id] = self.cart.get(product.id, 0) + 1000
        self.scan.clear()
        self.suggestions.hide()
        self.scan.setFocus()
        self.redraw()

    def redraw(self) -> None:
        self.table.setRowCount(len(self.cart))
        total = 0
        for row, (product_id, quantity) in enumerate(self.cart.items()):
            p = self.products[product_id]
            amount = line_total(p.price_cents, quantity)
            total += amount
            for column, value in enumerate((p.name, quantity_text(quantity),
                                            money(p.price_cents), money(amount))):
                self.table.setItem(row, column, QTableWidgetItem(value))
        self.total.setText(f"Total: {money(total)}")

    def selected(self) -> int | None:
        row = self.table.currentRow()
        return list(self.cart)[row] if 0 <= row < len(self.cart) else None

    def set_quantity(self) -> None:
        if (key := self.selected()) is None:
            return
        value, ok = QInputDialog.getText(self, "Quantity", "New quantity",
                                         text=quantity_text(self.cart[key]))
        if ok:
            try:
                quantity = to_units(value, 3)
            except ValueError as problem:
                QMessageBox.warning(self, "Quantity", str(problem))
                return
            if quantity:
                self.cart[key] = quantity
                self.redraw()

    def remove(self) -> None:
        if (key := self.selected()) is not None:
            del self.cart[key]
            self.redraw()

    def pay(self) -> None:
        if not self.cart:
            QMessageBox.information(self, "Empty cart",
                                    "The cart is empty. Search for a product and add it.")
            self.scan.setFocus()
            return
        try:
            cash = to_units(self.cash.text() or "0", 2)
            mpesa = to_units(self.mpesa.text() or "0", 2)
            with self.sessions.begin() as session:
                sale = checkout(session, self.user, self.token, self.cart,
                                cash, mpesa, self.reference.text())
                items = list(session.scalars(
                    select(SaleItem).where(SaleItem.sale_id == sale.id)))
                shop = load_settings(session)
        except (ValueError, PermissionError) as problem:
            QMessageBox.warning(self, "Sale not saved", str(problem))
            return
        except SQLAlchemyError:
            QMessageBox.warning(self, "Sale not saved", "Database error. Try again.")
            return
        paid = f"Cash received {money(cash)}   M-Pesa {money(mpesa)}"
        self.cart, self.token = {}, str(uuid4())
        for box in (self.cash, self.mpesa, self.reference):
            box.clear()
        self.redraw()
        shop["logo"] = receipt_logo(self.sessions, shop)
        show_receipt(self, sale, items, paid, shop)

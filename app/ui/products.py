"""Product list with search, add, edit and archive."""
from PySide6.QtWidgets import (QAbstractItemView, QDialog, QDialogButtonBox,
                               QFormLayout, QHBoxLayout, QHeaderView, QLineEdit,
                               QMessageBox, QPushButton, QTableWidget,
                               QTableWidgetItem, QVBoxLayout, QWidget)
from sqlalchemy.exc import SQLAlchemyError

from app.services import products as service
from app.services.auth import PERMISSIONS


def money(cents: int) -> str:
    return f"KSh {cents // 100:,}.{cents % 100:02d}"


class ProductDialog(QDialog):
    FIELDS = {"code": "Code", "name": "Name", "barcode": "Barcode",
              "cost": "Cost price", "price": "Selling price",
              "opening_stock": "Opening stock"}

    def __init__(self, parent, save, product=None) -> None:
        super().__init__(parent)
        self.save, self.result = save, None
        self.setWindowTitle("Edit product" if product else "Add product")
        form = QFormLayout(self)
        self.inputs = {}
        for key, label in self.FIELDS.items():
            if (product and key == "opening_stock") or (not product and key == "code"):
                continue  # new codes are made automatically; stock changes use Inventory
            self.inputs[key] = QLineEdit("0" if key == "opening_stock" else "")
            if key == "code":
                self.inputs[key].setReadOnly(True)
            form.addRow(label, self.inputs[key])
        if product:
            values = (product.code, product.name, product.barcode or "",
                      f"{product.cost_cents / 100:.2f}",
                      f"{product.price_cents / 100:.2f}")
            for box, value in zip(self.inputs.values(), values):
                box.setText(value)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.submit)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def submit(self) -> None:
        try:
            self.result = self.save({key: box.text() for key, box in self.inputs.items()})
        except (ValueError, PermissionError) as problem:
            QMessageBox.warning(self, "Not saved", str(problem))
        except SQLAlchemyError:
            QMessageBox.warning(self, "Not saved",
                                "Check that the code and barcode are not already used.")
        else:
            self.accept()


class ProductsPage(QWidget):
    def __init__(self, sessions, user) -> None:
        super().__init__()
        self.sessions, self.user, self.rows = sessions, user, []
        can_edit = "manage_products" in PERMISSIONS[user.role]
        self.search = QLineEdit(placeholderText="Search name, code or barcode")
        self.search.textChanged.connect(self.refresh)
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Code", "Name", "Cost", "Price", "Stock"])
        self.table.setColumnHidden(2, not can_edit)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        bar = QHBoxLayout()
        bar.addWidget(self.search)
        if can_edit:
            for label, action in (("Add", self.add), ("Edit", self.edit),
                                  ("Archive", self.archive)):
                button = QPushButton(label)
                button.clicked.connect(action)
                bar.addWidget(button)
        layout = QVBoxLayout(self)
        layout.addLayout(bar)
        layout.addWidget(self.table)
        self.refresh()

    def refresh(self) -> None:
        with self.sessions() as session:
            self.rows = service.search_products(session, self.search.text())
        self.table.clearSelection()
        self.table.setRowCount(len(self.rows))
        for row, p in enumerate(self.rows):
            stock = f"{p.quantity_milli / 1000:,.3f}".rstrip("0").rstrip(".")
            cells = (p.code, p.name, money(p.cost_cents), money(p.price_cents), stock)
            for column, text in enumerate(cells):
                self.table.setItem(row, column, QTableWidgetItem(text))

    def selected(self):
        rows = self.table.selectionModel().selectedRows()
        return self.rows[rows[0].row()] if rows else None

    def add(self) -> None:
        def save(values):
            with self.sessions.begin() as session:
                return service.create_product(session, self.user, **values).code
        dialog = ProductDialog(self, save)
        if dialog.exec():
            self.refresh()
            QMessageBox.information(self, "Product added",
                                    f"Product code: {dialog.result}")

    def edit(self) -> None:
        if not (product := self.selected()):
            return
        def save(values):
            with self.sessions.begin() as session:
                service.update_product(session, self.user, product.id, **values)
        if ProductDialog(self, save, product).exec():
            self.refresh()

    def archive(self) -> None:
        product = self.selected()
        if product and QMessageBox.question(
                self, "Archive", f"Archive {product.name}?") == QMessageBox.StandardButton.Yes:
            with self.sessions.begin() as session:
                service.archive_product(session, self.user, product.id)
            self.refresh()

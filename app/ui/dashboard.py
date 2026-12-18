"""Summary cards, sales charts, low stock and recent sales."""
from PySide6.QtCharts import (QBarCategoryAxis, QBarSeries, QBarSet, QChart,
                              QChartView, QHorizontalBarSeries, QValueAxis)
from PySide6.QtCore import QDate, QMargins, Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (QApplication, QFrame, QGridLayout, QHeaderView, QLabel,
                               QScrollArea, QVBoxLayout, QWidget)

from app.services.dashboard import build_dashboard
from app.ui.pos import quantity_text
from app.ui.products import money
from app.ui.reports import fill, make_table, money_signed

GREEN, BLUE = "#1f7a5c", "#2f6db5"


def chart_view(title: str, labels: list[str], values: list[float],
               color: str, horizontal: bool = False) -> QChartView:
    bars = QBarSet("KSh")
    bars.append(values)
    bars.setColor(QColor(color))
    series = QHorizontalBarSeries() if horizontal else QBarSeries()
    series.append(bars)
    dark = bool(QApplication.instance().property("dark"))
    chart = QChart()
    chart.setTheme(QChart.ChartTheme.ChartThemeDark if dark else QChart.ChartTheme.ChartThemeLight)
    chart.setBackgroundBrush(QColor("#1b252b" if dark else "#ffffff"))
    chart.setBackgroundRoundness(8)
    chart.addSeries(series)
    chart.setTitle(title)
    chart.legend().hide()
    chart.setMargins(QMargins(4, 4, 4, 4))
    names, amounts = QBarCategoryAxis(), QValueAxis()
    names.append(labels)
    amounts.setRange(0, max(values, default=0) * 1.15 or 100)
    amounts.setLabelFormat("%.0f")
    amounts.applyNiceNumbers()
    left, bottom = (names, amounts) if horizontal else (amounts, names)
    for axis, side in ((left, Qt.AlignmentFlag.AlignLeft),
                       (bottom, Qt.AlignmentFlag.AlignBottom)):
        chart.addAxis(axis, side)
        series.attachAxis(axis)
    view = QChartView(chart)
    view.setBackgroundBrush(QColor("#11181c" if dark else "#f4f6f8"))
    view.setFrameShape(QFrame.Shape.NoFrame)
    view.setRenderHint(QPainter.RenderHint.Antialiasing)
    view.setMinimumHeight(270)
    return view


def card(title: str, value: str, color: str) -> QFrame:
    frame = QFrame(objectName="card")
    frame.setStyleSheet(f"#card {{ border-left: 5px solid {color}; }}")
    layout = QVBoxLayout(frame)
    layout.addWidget(QLabel(title, objectName="cardTitle"))
    layout.addWidget(QLabel(value, objectName="cardValue"))
    return frame


class DashboardPage(QScrollArea):
    def __init__(self, sessions, user) -> None:
        super().__init__()
        self.sessions, self.user = sessions, user
        self.setWidgetResizable(True)
        self.refresh()

    def refresh(self) -> None:
        with self.sessions() as session:
            data = build_dashboard(session, self.user, QDate.currentDate().toPython())
        today, body = data["today"], QWidget()
        grid = QGridLayout(body)
        grid.setSpacing(14)
        grid.addWidget(QLabel("Dashboard", objectName="heading"), 0, 0, 1, 4)
        cards = (("Sales today", money(today["Sales"]), GREEN),
                 ("Expenses today", money(today["Expenses"]), "#c2571a"),
                 ("Gross profit today", money_signed(today["Gross profit"]), BLUE),
                 ("Net profit today", money_signed(today["Net profit"]), BLUE),
                 ("Products", str(data["product_count"]), "#6b7280"),
                 ("Stock value (cost)", money(data["stock_value"]), "#6b7280"),
                 ("Low stock items", str(len(data["low"])), "#c2571a"),
                 ("Sales made today", str(today["Number of sales"]), GREEN))
        for index, item in enumerate(cards):
            grid.addWidget(card(*item), 1 + index // 4, index % 4)
        grid.addWidget(chart_view(
            "Sales, last 7 days (KSh)", [f"{d:%a}" for d, _ in data["week"]],
            [cents / 100 for _, cents in data["week"]], GREEN), 3, 0, 1, 2)
        top = data["top"][::-1]  # best seller drawn at the top
        grid.addWidget(chart_view(
            "Top products this month (KSh)", [row[0][:22] for row in top],
            [row[2] / 100 for row in top], BLUE, horizontal=True), 3, 2, 1, 2)
        for column, title, headers, rows in (
                (0, "Recent sales", ["Time", "Receipt", "Total"],
                 [(f"{when:%d/%m %H:%M}", f"#{number}", money(total))
                  for number, when, total in data["recent"]]),
                (2, "Low stock", ["Product", "Left"],
                 [(name, quantity_text(qty)) for name, qty in data["low"]])):
            table = make_table(headers)
            table.verticalHeader().hide()
            table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
            table.setMinimumHeight(220)
            fill(table, rows)
            grid.addWidget(QLabel(title, objectName="cardTitle"), 4, column, 1, 2)
            grid.addWidget(table, 5, column, 1, 2)
        self.setWidget(body)

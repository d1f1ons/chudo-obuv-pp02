"""Вкладка «Заказы» для менеджера и администратора."""
from PyQt5.QtCore import QDateTime, Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QDateTimeEdit,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from db import DatabaseError
from services import (
    delete_order,
    delete_order_item,
    get_order_items,
    get_orders,
    update_order_date,
)
from ui_helpers import ask_confirm, format_money, format_size, show_error, show_warning


class EditDateDialog(QDialog):
    """Диалог изменения даты заказа."""

    def __init__(self, current_date, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Изменение даты заказа")
        layout = QVBoxLayout(self)
        self.date_edit = QDateTimeEdit(QDateTime(current_date))
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDisplayFormat("dd.MM.yyyy HH:mm")
        layout.addWidget(self.date_edit)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_date(self):
        return self.date_edit.dateTime().toPyDateTime()


class OrdersTab(QWidget):
    data_changed = pyqtSignal()
    new_order_requested = pyqtSignal()

    def __init__(self, role):
        super().__init__()
        self.is_admin = role == "admin"
        self.orders = []
        self.items = []

        layout = QVBoxLayout(self)

        buttons_layout = QHBoxLayout()
        new_button = QPushButton("Новый заказ")
        new_button.clicked.connect(self.new_order_requested.emit)
        delete_button = QPushButton("Удалить заказ")
        delete_button.clicked.connect(self.delete_selected_order)
        buttons_layout.addWidget(new_button)
        buttons_layout.addWidget(delete_button)
        if self.is_admin:
            edit_date_button = QPushButton("Изменить дату")
            edit_date_button.clicked.connect(self.edit_order_date)
            delete_item_button = QPushButton("Удалить позицию заказа")
            delete_item_button.clicked.connect(self.delete_selected_item)
            buttons_layout.addWidget(edit_date_button)
            buttons_layout.addWidget(delete_item_button)
        buttons_layout.addStretch()
        layout.addLayout(buttons_layout)

        splitter = QSplitter(Qt.Vertical)
        self.orders_table = QTableWidget(0, 4)
        self.orders_table.setHorizontalHeaderLabels(["№", "Дата", "Клиент", "Сумма"])
        self.setup_table(self.orders_table)
        self.orders_table.itemSelectionChanged.connect(self.load_items)
        splitter.addWidget(self.orders_table)

        self.items_table = QTableWidget(0, 5)
        self.items_table.setHorizontalHeaderLabels(
            ["Товар", "Размер", "Кол-во", "Цена за ед.", "Итого"]
        )
        self.setup_table(self.items_table)
        splitter.addWidget(self.items_table)
        layout.addWidget(QLabel("Заказы (ниже — состав выбранного заказа):"))
        layout.addWidget(splitter)

        self.reload()

    @staticmethod
    def setup_table(table):
        table.setEditTriggers(QTableWidget.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectRows)
        table.setSelectionMode(QTableWidget.SingleSelection)
        table.horizontalHeader().setStretchLastSection(True)

    def selected_order(self):
        row = self.orders_table.currentRow()
        if row < 0 or row >= len(self.orders):
            return None
        return self.orders[row]

    def reload(self, select_order_id=None):
        """Обновляет таблицу заказов; можно вернуть выделение на заказ."""
        try:
            self.orders = get_orders()
        except DatabaseError as error:
            show_error(self, str(error))
            return
        self.orders_table.blockSignals(True)
        self.orders_table.setRowCount(len(self.orders))
        selected_row = -1
        for row, order in enumerate(self.orders):
            date_text = order["order_date"].strftime("%d.%m.%Y %H:%M")
            self.orders_table.setItem(row, 0, QTableWidgetItem(str(order["id"])))
            self.orders_table.setItem(row, 1, QTableWidgetItem(date_text))
            self.orders_table.setItem(row, 2, QTableWidgetItem(order["full_name"]))
            self.orders_table.setItem(row, 3, QTableWidgetItem(format_money(order["total"])))
            if order["id"] == select_order_id:
                selected_row = row
        self.orders_table.resizeColumnsToContents()
        if selected_row >= 0:
            self.orders_table.selectRow(selected_row)
        self.orders_table.blockSignals(False)
        self.load_items()

    def load_items(self):
        order = self.selected_order()
        if order is None:
            self.items_table.setRowCount(0)
            return
        try:
            self.items = get_order_items(order["id"])
        except DatabaseError as error:
            show_error(self, str(error))
            return
        self.items_table.setRowCount(len(self.items))
        for row, item in enumerate(self.items):
            self.items_table.setItem(row, 0, QTableWidgetItem(item["product_name"]))
            self.items_table.setItem(row, 1, QTableWidgetItem(format_size(item["size_value"])))
            self.items_table.setItem(row, 2, QTableWidgetItem(str(item["quantity"])))
            self.items_table.setItem(row, 3, QTableWidgetItem(format_money(item["unit_price"])))
            self.items_table.setItem(row, 4, QTableWidgetItem(format_money(item["line_total"])))
        self.items_table.resizeColumnsToContents()

    def delete_selected_order(self):
        order = self.selected_order()
        if order is None:
            show_warning(self, "Выберите заказ для удаления.")
            return
        if not ask_confirm(self, f"Удалить заказ №{order['id']}?"):
            return
        try:
            delete_order(order["id"])
        except DatabaseError as error:
            show_error(self, str(error))
            return
        self.reload()
        self.data_changed.emit()

    def edit_order_date(self):
        order = self.selected_order()
        if order is None:
            show_warning(self, "Выберите заказ.")
            return
        dialog = EditDateDialog(order["order_date"], self)
        if dialog.exec_() != QDialog.Accepted:
            return
        try:
            update_order_date(order["id"], dialog.get_date())
        except DatabaseError as error:
            show_error(self, str(error))
            return
        self.reload(select_order_id=order["id"])
        self.data_changed.emit()

    def delete_selected_item(self):
        order = self.selected_order()
        item_row = self.items_table.currentRow()
        if order is None or item_row < 0:
            show_warning(self, "Выберите заказ и позицию в его составе.")
            return
        if not ask_confirm(self, "Удалить выбранную позицию из заказа?"):
            return
        try:
            delete_order_item(self.items[item_row]["id"])
        except DatabaseError as error:
            show_error(self, str(error))
            return
        self.reload(select_order_id=order["id"])
        self.data_changed.emit()

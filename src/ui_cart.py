"""Корзина и подтверждение заказа."""
from PyQt5.QtWidgets import (
    QComboBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from config import APP_TITLE
from db import DatabaseError
from services import create_order, get_all_users
from ui_helpers import format_money, format_size, show_error, show_info, show_warning


class CartDialog(QDialog):
    def __init__(self, cart_items, current_user, can_choose_client, parent=None):
        super().__init__(parent)
        self.cart_items = cart_items
        self.current_user = current_user
        self.order_created = False
        self.setWindowTitle(f"{APP_TITLE} — корзина")
        self.setMinimumSize(620, 380)

        layout = QVBoxLayout(self)

        # Менеджер и администратор могут оформить заказ на любого клиента
        self.client_combo = QComboBox()
        if can_choose_client:
            self.load_clients()
            layout.addWidget(QLabel("Клиент:"))
            layout.addWidget(self.client_combo)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Товар", "Размер", "Кол-во", "Цена за ед.", "Сумма"])
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table)

        self.total_label = QLabel()
        layout.addWidget(self.total_label)

        buttons_layout = QHBoxLayout()
        remove_button = QPushButton("Удалить позицию")
        remove_button.clicked.connect(self.remove_selected)
        confirm_button = QPushButton("Подтвердить заказ")
        confirm_button.clicked.connect(self.confirm_order)
        buttons_layout.addWidget(remove_button)
        buttons_layout.addStretch()
        buttons_layout.addWidget(confirm_button)
        layout.addLayout(buttons_layout)

        self.refresh_table()

    def load_clients(self):
        try:
            users = get_all_users()
        except DatabaseError as error:
            show_error(self, str(error))
            return
        for user in users:
            self.client_combo.addItem(user["full_name"], user["id"])
        index = self.client_combo.findData(self.current_user["id"])
        if index >= 0:
            self.client_combo.setCurrentIndex(index)

    def refresh_table(self):
        self.table.setRowCount(len(self.cart_items))
        total = 0
        for row, item in enumerate(self.cart_items):
            line_total = item["price"] * item["quantity"]
            total += line_total
            self.table.setItem(row, 0, QTableWidgetItem(item["product_name"]))
            self.table.setItem(row, 1, QTableWidgetItem(format_size(item["size_value"])))
            self.table.setItem(row, 2, QTableWidgetItem(str(item["quantity"])))
            self.table.setItem(row, 3, QTableWidgetItem(format_money(item["price"])))
            self.table.setItem(row, 4, QTableWidgetItem(format_money(line_total)))
        self.total_label.setText(f"<b>Итого: {format_money(total)}</b>")
        self.table.resizeColumnsToContents()

    def remove_selected(self):
        row = self.table.currentRow()
        if row < 0:
            show_warning(self, "Выберите позицию для удаления.")
            return
        del self.cart_items[row]
        self.refresh_table()

    def confirm_order(self):
        if not self.cart_items:
            show_warning(self, "Корзина пуста. Добавьте товары из каталога.")
            return
        user_id = self.client_combo.currentData()
        if user_id is None:
            user_id = self.current_user["id"]
        try:
            order_id = create_order(user_id, self.cart_items)
        except ValueError as error:
            # Ошибка проверки (например, не хватает остатка) — транзакция уже откатана
            show_warning(self, str(error))
            return
        except DatabaseError as error:
            show_error(self, str(error))
            return
        show_info(self, f"Заказ №{order_id} успешно оформлен.")
        self.cart_items.clear()
        self.order_created = True
        self.accept()

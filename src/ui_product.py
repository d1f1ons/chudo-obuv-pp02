"""Карточка товара: полная информация, размерный ряд, добавление в корзину."""
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QComboBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from config import APP_TITLE
from db import DatabaseError
from services import get_product_sizes
from ui_helpers import (
    format_money,
    format_size,
    load_product_pixmap,
    show_error,
    show_info,
    show_warning,
)


class ProductDialog(QDialog):
    def __init__(self, product, cart_items, parent=None):
        super().__init__(parent)
        self.product = product
        self.cart_items = cart_items
        self.sizes = []
        self.setWindowTitle(f"{APP_TITLE} — {product['name']}")
        self.setMinimumWidth(520)

        try:
            self.sizes = get_product_sizes(product["id"])
        except DatabaseError as error:
            show_error(self, str(error))

        self.build_ui()
        self.fill_size_combo()

    def build_ui(self):
        layout = QVBoxLayout(self)

        top_layout = QHBoxLayout()
        image_label = QLabel()
        image_label.setPixmap(load_product_pixmap(self.product["image_path"], 160, 160))
        top_layout.addWidget(image_label)

        form_layout = QFormLayout()
        form_layout.addRow("Категория:", QLabel(self.product["category"]))
        form_layout.addRow("Наименование:", QLabel(self.product["name"]))
        form_layout.addRow("Производитель:", QLabel(self.product["manufacturer"]))
        form_layout.addRow("Состав:", QLabel(self.product["composition"]))
        description_label = QLabel(self.product["description"] or "—")
        description_label.setWordWrap(True)
        form_layout.addRow("Описание:", description_label)
        form_layout.addRow("Цена:", QLabel(format_money(self.product["final_price"])))
        form_layout.addRow("Всего пар:", QLabel(str(self.product["total_qty"])))
        top_layout.addLayout(form_layout, 1)
        layout.addLayout(top_layout)

        # Размерный ряд: все размеры модели и остатки
        layout.addWidget(QLabel("<b>Размерный ряд</b>"))
        self.sizes_table = QTableWidget(len(self.sizes), 3)
        self.sizes_table.setHorizontalHeaderLabels(["Размер", "Остаток, пар", "Доступен для заказа"])
        self.sizes_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.sizes_table.horizontalHeader().setStretchLastSection(True)
        self.sizes_table.setMaximumHeight(170)
        for row, size in enumerate(self.sizes):
            self.sizes_table.setItem(row, 0, QTableWidgetItem(format_size(size["size_value"])))
            self.sizes_table.setItem(row, 1, QTableWidgetItem(str(size["quantity"])))
            if size["quantity"] > 0:
                available_text = "Да"
            else:
                available_text = "Нет"
            self.sizes_table.setItem(row, 2, QTableWidgetItem(available_text))
        layout.addWidget(self.sizes_table)

        # Выбор размера и количества
        order_layout = QHBoxLayout()
        order_layout.addWidget(QLabel("Размер:"))
        self.size_combo = QComboBox()
        self.size_combo.currentIndexChanged.connect(self.update_quantity_limit)
        order_layout.addWidget(self.size_combo, 1)
        order_layout.addWidget(QLabel("Количество:"))
        # QSpinBox не даёт ввести текст или отрицательное число
        self.quantity_spin = QSpinBox()
        self.quantity_spin.setMinimum(1)
        order_layout.addWidget(self.quantity_spin)
        self.add_button = QPushButton("Добавить в корзину")
        self.add_button.clicked.connect(self.add_to_cart)
        order_layout.addWidget(self.add_button)
        layout.addLayout(order_layout)

    def get_available(self, size):
        """Остаток размера минус то, что уже лежит в корзине."""
        in_cart = 0
        for item in self.cart_items:
            same_product = item["product_id"] == self.product["id"]
            same_size = item["size_id"] == size["id"]
            if same_product and same_size:
                in_cart += item["quantity"]
        return size["quantity"] - in_cart

    def fill_size_combo(self):
        self.size_combo.blockSignals(True)
        self.size_combo.clear()
        for size in self.sizes:
            available = self.get_available(size)
            if available > 0:
                text = f"{format_size(size['size_value'])} (доступно: {available})"
                self.size_combo.addItem(text, (size, available))
        self.size_combo.blockSignals(False)
        has_sizes = self.size_combo.count() > 0
        self.add_button.setEnabled(has_sizes)
        self.quantity_spin.setEnabled(has_sizes)
        self.update_quantity_limit()

    def update_quantity_limit(self):
        data = self.size_combo.currentData()
        if data is None:
            self.quantity_spin.setMaximum(1)
            return
        available = data[1]
        self.quantity_spin.setMaximum(available)
        self.quantity_spin.setValue(1)

    def add_to_cart(self):
        data = self.size_combo.currentData()
        if data is None:
            show_warning(self, "Нет доступных размеров для заказа.")
            return
        size, available = data
        quantity = self.quantity_spin.value()
        if quantity <= 0 or quantity > available:
            show_warning(self, "Недопустимое количество: оно не может превышать остаток на складе.")
            return

        # Если такая позиция уже есть в корзине — увеличиваем количество
        for item in self.cart_items:
            same_product = item["product_id"] == self.product["id"]
            same_size = item["size_id"] == size["id"]
            if same_product and same_size:
                item["quantity"] += quantity
                break
        else:
            self.cart_items.append(
                {
                    "product_id": self.product["id"],
                    "product_name": self.product["name"],
                    "size_id": size["id"],
                    "size_value": size["size_value"],
                    "quantity": quantity,
                    "price": self.product["final_price"],
                }
            )
        show_info(self, "Товар добавлен в корзину.")
        self.fill_size_combo()

"""Вкладка «Каталог»: карточки товаров, поиск, фильтр, сортировка."""
from PyQt5.QtCore import QSize, Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QVBoxLayout,
    QWidget,
)

from config import DISCOUNT_PERCENT, LOW_STOCK_LIMIT
from db import DatabaseError
from services import get_catalog
from ui_helpers import format_money, load_product_pixmap, show_error
from ui_product import ProductDialog

ALL_CATEGORIES = "Все категории"
SORT_NONE = "Без сортировки"
SORT_ASC = "Цена: по возрастанию"
SORT_DESC = "Цена: по убыванию"
CARD_HEIGHT = 130


class ProductCard(QFrame):
    """Одна карточка товара. При клике отправляет сигнал clicked."""

    clicked = pyqtSignal()

    def __init__(self, product):
        super().__init__()
        self.setObjectName("product_card")
        self.setCursor(Qt.PointingHandCursor)

        # Светло-красная подсветка, если на складе <= 3 пар
        if product["total_qty"] <= LOW_STOCK_LIMIT:
            background = "#ffcccc"
        else:
            background = "#ffffff"
        self.setStyleSheet(
            f"#product_card {{ background-color: {background}; border: 1px solid #bbbbbb; }}"
        )

        layout = QHBoxLayout(self)

        image_label = QLabel()
        image_label.setFixedSize(110, 110)
        image_label.setAlignment(Qt.AlignCenter)
        image_label.setPixmap(load_product_pixmap(product["image_path"], 110, 110))
        layout.addWidget(image_label)

        info_layout = QVBoxLayout()
        title_label = QLabel(f"<b>{product['category']} | {product['name']}</b>")
        info_layout.addWidget(title_label)
        info_layout.addWidget(QLabel(f"Производитель: {product['manufacturer']}"))
        composition_label = QLabel(f"Состав: {product['composition']}")
        composition_label.setWordWrap(True)
        info_layout.addWidget(composition_label)
        layout.addLayout(info_layout, 1)

        side_layout = QVBoxLayout()
        side_layout.addWidget(QLabel(self.build_price_html(product)))
        side_layout.addWidget(QLabel(f"Всего пар: {product['total_qty']}"))
        layout.addLayout(side_layout)

    @staticmethod
    def build_price_html(product):
        """Цена; при скидке — старая зачёркнута, новая выделена."""
        if product["has_discount"]:
            return (
                f"<s style='color:gray'>{format_money(product['price'])}</s><br>"
                f"<b style='color:#cc0000'>{format_money(product['final_price'])}</b> "
                f"(-{DISCOUNT_PERCENT}%)"
            )
        return f"<b>{format_money(product['price'])}</b>"

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit()
        super().mouseReleaseEvent(event)


class CatalogTab(QWidget):
    cart_changed = pyqtSignal()

    def __init__(self, cart_items):
        super().__init__()
        self.cart_items = cart_items
        self.products = []

        layout = QVBoxLayout(self)

        # Панель поиска, фильтра и сортировки
        controls_layout = QHBoxLayout()
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Поиск по наименованию и описанию")
        self.category_combo = QComboBox()
        self.sort_combo = QComboBox()
        self.sort_combo.addItems([SORT_NONE, SORT_ASC, SORT_DESC])
        controls_layout.addWidget(self.search_edit, 2)
        controls_layout.addWidget(self.category_combo, 1)
        controls_layout.addWidget(self.sort_combo, 1)
        layout.addLayout(controls_layout)

        self.list_widget = QListWidget()
        self.list_widget.setSelectionMode(QListWidget.NoSelection)
        layout.addWidget(self.list_widget)

        # Все три фильтра работают совместно и сразу при изменении
        self.search_edit.textChanged.connect(self.apply_filters)
        self.category_combo.currentIndexChanged.connect(self.apply_filters)
        self.sort_combo.currentIndexChanged.connect(self.apply_filters)

        self.reload()

    def reload(self):
        """Перечитывает каталог из БД (после заказов и изменений)."""
        try:
            self.products = get_catalog()
        except DatabaseError as error:
            show_error(self, str(error))
            return
        self.fill_categories()
        self.apply_filters()

    def fill_categories(self):
        """Заполняет список категорий, сохраняя текущий выбор."""
        previous = self.category_combo.currentText()
        categories = sorted({product["category"] for product in self.products})
        self.category_combo.blockSignals(True)
        self.category_combo.clear()
        self.category_combo.addItem(ALL_CATEGORIES)
        self.category_combo.addItems(categories)
        index = self.category_combo.findText(previous)
        if index >= 0:
            self.category_combo.setCurrentIndex(index)
        self.category_combo.blockSignals(False)

    def apply_filters(self):
        """Поиск + категория + сортировка, затем перерисовка списка."""
        search_text = self.search_edit.text().strip().lower()
        category = self.category_combo.currentText()

        visible = []
        for product in self.products:
            if category != ALL_CATEGORIES and product["category"] != category:
                continue
            name_text = product["name"].lower()
            description_text = (product["description"] or "").lower()
            if search_text and search_text not in name_text and search_text not in description_text:
                continue
            visible.append(product)

        sort_mode = self.sort_combo.currentText()
        if sort_mode == SORT_ASC:
            visible.sort(key=lambda item: item["final_price"])
        elif sort_mode == SORT_DESC:
            visible.sort(key=lambda item: item["final_price"], reverse=True)

        self.show_products(visible)

    def show_products(self, products):
        self.list_widget.clear()
        for product in products:
            card = ProductCard(product)
            card.clicked.connect(lambda current=product: self.open_product(current))
            item = QListWidgetItem()
            item.setSizeHint(QSize(0, CARD_HEIGHT))
            self.list_widget.addItem(item)
            self.list_widget.setItemWidget(item, card)

    def open_product(self, product):
        dialog = ProductDialog(product, self.cart_items, self)
        dialog.exec_()
        self.cart_changed.emit()

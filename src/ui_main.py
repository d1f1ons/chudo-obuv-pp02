"""Главное окно: вкладки по ролям, ФИО пользователя справа вверху."""
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from config import APP_TITLE
from ui_cart import CartDialog
from ui_catalog import CatalogTab
from ui_helpers import show_info
from ui_orders import OrdersTab

# Какие вкладки доступны каждой роли
ROLE_TABS = {
    "admin": ["catalog", "orders"],
    "manager": ["catalog", "orders"],
    "user": ["catalog"],
}


class MainWindow(QMainWindow):
    def __init__(self, user):
        super().__init__()
        self.user = user
        self.cart_items = []
        self.setWindowTitle(APP_TITLE)
        self.resize(1000, 700)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        # Шапка: название слева, корзина и ФИО справа
        header_layout = QHBoxLayout()
        header_layout.addWidget(QLabel(f"<h2>{APP_TITLE}</h2>"))
        header_layout.addStretch()
        self.cart_button = QPushButton()
        self.cart_button.clicked.connect(self.open_cart)
        header_layout.addWidget(self.cart_button)
        user_label = QLabel(f"<b>{user['full_name']}</b> ({user['role']})")
        user_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        header_layout.addWidget(user_label)
        layout.addLayout(header_layout)

        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        self.catalog_tab = None
        self.orders_tab = None
        allowed_tabs = ROLE_TABS.get(user["role"], ["catalog"])
        if "catalog" in allowed_tabs:
            self.catalog_tab = CatalogTab(self.cart_items)
            self.catalog_tab.cart_changed.connect(self.update_cart_button)
            self.tabs.addTab(self.catalog_tab, "Каталог")
        if "orders" in allowed_tabs:
            self.orders_tab = OrdersTab(user["role"])
            self.orders_tab.data_changed.connect(self.reload_catalog)
            self.orders_tab.new_order_requested.connect(self.open_cart)
            self.tabs.addTab(self.orders_tab, "Заказы")

        self.update_cart_button()

    def update_cart_button(self):
        self.cart_button.setText(f"Корзина ({len(self.cart_items)})")

    def reload_catalog(self):
        if self.catalog_tab is not None:
            self.catalog_tab.reload()

    def open_cart(self):
        if not self.cart_items:
            show_info(self, "Корзина пуста. Откройте товар в каталоге и добавьте его в корзину.")
            return
        can_choose_client = self.user["role"] in ("admin", "manager")
        dialog = CartDialog(self.cart_items, self.user, can_choose_client, self)
        dialog.exec_()
        self.update_cart_button()
        if dialog.order_created:
            # Остатки изменились: каталог и заказы обновляем без перезапуска
            self.reload_catalog()
            if self.orders_tab is not None:
                self.orders_tab.reload()

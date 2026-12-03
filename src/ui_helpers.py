"""Общие функции интерфейса: диалоги MessageBox, картинки, формат денег."""
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap
from PyQt5.QtWidgets import QMessageBox

from config import IMAGES_DIR, PLACEHOLDER_PATH, APP_TITLE


def show_message(parent, icon, title, text):
    """Единая точка показа сообщений с иконкой."""
    box = QMessageBox(parent)
    box.setIcon(icon)
    box.setWindowTitle(f"{APP_TITLE} — {title}")
    box.setText(text)
    box.exec_()


def show_error(parent, text):
    show_message(parent, QMessageBox.Critical, "Ошибка", text)


def show_warning(parent, text):
    show_message(parent, QMessageBox.Warning, "Внимание", text)


def show_info(parent, text):
    show_message(parent, QMessageBox.Information, "Сообщение", text)


def ask_confirm(parent, text):
    """Вопрос Да/Нет; True, если пользователь нажал «Да»."""
    answer = QMessageBox.question(
        parent,
        "Подтверждение",
        text,
        QMessageBox.Yes | QMessageBox.No,
        QMessageBox.No,
    )
    return answer == QMessageBox.Yes


def load_product_pixmap(image_name, width, height):
    """Картинка товара или заглушка picture.png, если файла нет."""
    path = PLACEHOLDER_PATH
    if image_name:
        candidate = IMAGES_DIR / image_name
        if candidate.is_file():
            path = candidate
    pixmap = QPixmap(str(path))
    if pixmap.isNull():
        pixmap = QPixmap(str(PLACEHOLDER_PATH))
    return pixmap.scaled(width, height, Qt.KeepAspectRatio, Qt.SmoothTransformation)


def format_money(value):
    """12345.5 -> '12 345.50 ₽'."""
    return f"{value:,.2f} ₽".replace(",", " ")


def format_size(value):
    """40.0 -> '40', 40.5 -> '40.5'."""
    return f"{value:g}"

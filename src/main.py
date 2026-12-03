"""Точка входа: «Чудо Обувь: Менеджер заказов»."""
import os
import sys
import traceback

import PyQt5

# Явно указываем Qt, где лежат его плагины (нужно для Python из Microsoft Store)
qt_plugins_path = os.path.join(os.path.dirname(PyQt5.__file__), "Qt5", "plugins")
os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = os.path.join(qt_plugins_path, "platforms")

from PyQt5.QtWidgets import QApplication, QDialog

from config import APP_TITLE
from ui_helpers import show_error
from ui_login import LoginDialog
from ui_main import MainWindow

def handle_unexpected_error(error_type, error, error_traceback):
    """Последняя линия защиты: приложение не падает, а показывает сообщение."""
    traceback.print_exception(error_type, error, error_traceback)
    show_error(None, f"Непредвиденная ошибка:\n{error}")


def main():
    sys.excepthook = handle_unexpected_error
    app = QApplication(sys.argv)
    app.setApplicationName(APP_TITLE)

    login_dialog = LoginDialog()
    if login_dialog.exec_() != QDialog.Accepted:
        return 0

    window = MainWindow(login_dialog.user)
    window.show()
    return app.exec_()


if __name__ == "__main__":
    sys.exit(main())

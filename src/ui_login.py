"""Окно входа по логину (без пароля)."""
from PyQt5.QtWidgets import QDialog, QLabel, QLineEdit, QPushButton, QVBoxLayout

from config import APP_TITLE
from db import DatabaseError
from services import find_user_by_login
from ui_helpers import show_error, show_warning


class LoginDialog(QDialog):
    def __init__(self):
        super().__init__()
        self.user = None
        self.setWindowTitle(f"{APP_TITLE} — вход")
        self.setMinimumWidth(340)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Введите логин:"))
        self.login_edit = QLineEdit()
        self.login_edit.setPlaceholderText("например: admin, manager, client1")
        self.login_edit.returnPressed.connect(self.try_login)
        layout.addWidget(self.login_edit)
        login_button = QPushButton("Войти")
        login_button.clicked.connect(self.try_login)
        layout.addWidget(login_button)

    def try_login(self):
        login = self.login_edit.text().strip()
        if not login:
            show_warning(self, "Введите логин.")
            return
        try:
            user = find_user_by_login(login)
        except DatabaseError as error:
            show_error(self, str(error))
            return
        if user is None:
            show_warning(self, "Пользователь с таким логином не найден.")
            return
        self.user = user
        self.accept()

"""Настройки приложения «Чудо Обувь»."""
import os
from pathlib import Path

# Корень проекта (на уровень выше папки src)
BASE_DIR = Path(__file__).resolve().parent.parent
RESOURCES_DIR = BASE_DIR / "resources"
IMAGES_DIR = RESOURCES_DIR / "images"
PLACEHOLDER_PATH = RESOURCES_DIR / "picture.png"

ENV_FILE = BASE_DIR / ".env"


def load_env_file():
    """Читает простой файл .env (строки KEY=VALUE) без сторонних библиотек."""
    if not ENV_FILE.is_file():
        return
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


load_env_file()

APP_TITLE = "Чудо Обувь: Менеджер заказов"

# Порог для красной подсветки и размер скидки по ТЗ
LOW_STOCK_LIMIT = 3
DISCOUNT_PERCENT = 25

# Параметры подключения; значения можно переопределить переменными окружения
DB_CONFIG = {
    "host": os.getenv("CHUDO_DB_HOST", "localhost"),
    "port": os.getenv("CHUDO_DB_PORT", "5432"),
    "dbname": os.getenv("CHUDO_DB_NAME", "chudo_obuv"),
    "user": os.getenv("CHUDO_DB_USER", "postgres"),
    "password": os.getenv("CHUDO_DB_PASSWORD", "postgres"),
}

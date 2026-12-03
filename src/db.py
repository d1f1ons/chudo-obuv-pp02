"""Подключение к PostgreSQL и выполнение запросов."""
import psycopg2
from psycopg2.extras import RealDictCursor

from config import DB_CONFIG


class DatabaseError(Exception):
    """Ошибка работы с БД: текст можно сразу показывать пользователю."""


def get_connection():
    """Открывает новое соединение с БД."""
    try:
        connection = psycopg2.connect(**DB_CONFIG)
    except psycopg2.Error as error:
        raise DatabaseError(f"Не удалось подключиться к PostgreSQL:\n{error}") from error
    return connection


def fetch_all(sql, params=None):
    """Выполняет SELECT и возвращает список словарей."""
    connection = get_connection()
    try:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(sql, params)
            rows = cursor.fetchall()
        return rows
    except psycopg2.Error as error:
        raise DatabaseError(f"Ошибка выполнения запроса:\n{error}") from error
    finally:
        connection.close()


def execute(sql, params=None):
    """Выполняет INSERT/UPDATE/DELETE; при ошибке откатывает изменения."""
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(sql, params)
        connection.commit()
    except psycopg2.Error as error:
        connection.rollback()
        raise DatabaseError(f"Ошибка изменения данных:\n{error}") from error
    finally:
        connection.close()

"""Бизнес-логика: каталог, скидки, заказы. Все обращения к БД идут отсюда."""
from decimal import Decimal

import psycopg2
from psycopg2.extras import RealDictCursor

from config import DISCOUNT_PERCENT
from db import DatabaseError, execute, fetch_all, get_connection

# Условие "у товара был заказ в предыдущем календарном месяце".
# Пример: сегодня 15 декабря -> ищем заказы с 1 ноября (включительно) по 1 декабря (не включая).
PREVIOUS_MONTH_ORDER_EXISTS = """
    EXISTS (
        SELECT 1
        FROM order_items oi
        JOIN orders o ON o.id = oi.order_id
        WHERE oi.product_id = p.id
          AND o.order_date >= date_trunc('month', LOCALTIMESTAMP) - interval '1 month'
          AND o.order_date <  date_trunc('month', LOCALTIMESTAMP)
    )
"""

# Каталог: суммарное количество пар считается подзапросом по всем размерам
CATALOG_SQL = f"""
    SELECT p.id,
           p.name,
           p.category,
           p.manufacturer,
           p.composition,
           p.description,
           p.price,
           p.image_path,
           COALESCE((SELECT SUM(si.quantity)
                     FROM stock_items si
                     WHERE si.product_id = p.id), 0) AS total_qty,
           NOT {PREVIOUS_MONTH_ORDER_EXISTS} AS has_discount
    FROM products p
    ORDER BY p.name
"""

PRICE_SQL = f"""
    SELECT p.price,
           NOT {PREVIOUS_MONTH_ORDER_EXISTS} AS has_discount
    FROM products p
    WHERE p.id = %s
"""


def calc_final_price(price, has_discount):
    """Возвращает цену с учётом скидки (Decimal, 2 знака)."""
    price = Decimal(price)
    if not has_discount:
        return price
    factor = Decimal(100 - DISCOUNT_PERCENT) / Decimal(100)
    return (price * factor).quantize(Decimal("0.01"))


def get_catalog():
    """Список товаров с итоговой ценой и суммарным остатком."""
    rows = fetch_all(CATALOG_SQL)
    for row in rows:
        row["total_qty"] = int(row["total_qty"])
        row["final_price"] = calc_final_price(row["price"], row["has_discount"])
    return rows


def get_product_sizes(product_id):
    """Размерный ряд модели с остатками по каждому размеру."""
    sql = """
        SELECT sz.id, sz.size_value, si.quantity
        FROM stock_items si
        JOIN sizes sz ON sz.id = si.size_id
        WHERE si.product_id = %s
        ORDER BY sz.size_value
    """
    return fetch_all(sql, (product_id,))


def find_user_by_login(login):
    """Ищет пользователя по логину; возвращает словарь или None."""
    sql = """
        SELECT u.id, u.login, u.full_name, r.name AS role
        FROM users u
        JOIN roles r ON r.id = u.role_id
        WHERE u.login = %s
    """
    rows = fetch_all(sql, (login,))
    if not rows:
        return None
    return rows[0]


def get_all_users():
    """Все пользователи (для выбора клиента при создании заказа)."""
    return fetch_all("SELECT id, full_name FROM users ORDER BY full_name")


def get_orders():
    """Список заказов: номер, дата, ФИО клиента, сумма."""
    sql = """
        SELECT o.id,
               o.order_date,
               u.full_name,
               COALESCE(SUM(oi.quantity * oi.unit_price), 0) AS total
        FROM orders o
        JOIN users u ON u.id = o.user_id
        LEFT JOIN order_items oi ON oi.order_id = o.id
        GROUP BY o.id, o.order_date, u.full_name
        ORDER BY o.order_date DESC, o.id DESC
    """
    return fetch_all(sql)


def get_order_items(order_id):
    """Состав заказа: товар, размер, количество, цена за единицу, сумма."""
    sql = """
        SELECT oi.id,
               p.name AS product_name,
               sz.size_value,
               oi.quantity,
               oi.unit_price,
               oi.quantity * oi.unit_price AS line_total
        FROM order_items oi
        JOIN products p ON p.id = oi.product_id
        JOIN sizes sz ON sz.id = oi.size_id
        WHERE oi.order_id = %s
        ORDER BY oi.id
    """
    return fetch_all(sql, (order_id,))


def _add_item_to_order(cursor, order_id, item):
    """Одна позиция заказа внутри открытой транзакции."""
    quantity = int(item["quantity"])
    if quantity <= 0:
        raise ValueError("Количество должно быть больше нуля.")

    # Блокируем строку остатка, чтобы два заказа не списали одни и те же пары
    cursor.execute(
        "SELECT quantity FROM stock_items WHERE product_id = %s AND size_id = %s FOR UPDATE",
        (item["product_id"], item["size_id"]),
    )
    stock_row = cursor.fetchone()
    if stock_row is None or stock_row["quantity"] < quantity:
        raise ValueError(
            f"Недостаточно товара «{item['product_name']}» (размер {item['size_value']:g}) на складе."
        )

    # Цену и скидку считаем заново на сервере, чтобы зафиксировать актуальную
    cursor.execute(PRICE_SQL, (item["product_id"],))
    price_row = cursor.fetchone()
    unit_price = calc_final_price(price_row["price"], price_row["has_discount"])

    cursor.execute(
        "UPDATE stock_items SET quantity = quantity - %s WHERE product_id = %s AND size_id = %s",
        (quantity, item["product_id"], item["size_id"]),
    )
    cursor.execute(
        """
        INSERT INTO order_items (order_id, product_id, size_id, quantity, unit_price)
        VALUES (%s, %s, %s, %s, %s)
        """,
        (order_id, item["product_id"], item["size_id"], quantity, unit_price),
    )


def create_order(user_id, cart_items):
    """Создаёт заказ одной транзакцией. При любой ошибке — rollback."""
    if not cart_items:
        raise ValueError("Корзина пуста.")
    connection = get_connection()
    try:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("INSERT INTO orders (user_id) VALUES (%s) RETURNING id", (user_id,))
            order_id = cursor.fetchone()["id"]
            for item in cart_items:
                _add_item_to_order(cursor, order_id, item)
        # commit только если все позиции прошли успешно
        connection.commit()
        return order_id
    except ValueError:
        connection.rollback()
        raise
    except psycopg2.Error as error:
        connection.rollback()
        raise DatabaseError(f"Заказ не оформлен, изменения отменены:\n{error}") from error
    finally:
        connection.close()


def delete_order(order_id):
    """Удаляет заказ (позиции удаляются каскадом)."""
    execute("DELETE FROM orders WHERE id = %s", (order_id,))


def update_order_date(order_id, new_date):
    """Меняет дату заказа (только администратор)."""
    execute("UPDATE orders SET order_date = %s WHERE id = %s", (new_date, order_id))


def delete_order_item(item_id):
    """Удаляет одну позицию заказа (только администратор)."""
    execute("DELETE FROM order_items WHERE id = %s", (item_id,))

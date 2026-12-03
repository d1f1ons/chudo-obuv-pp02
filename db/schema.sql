-- =====================================================================
-- Чудо Обувь: структура базы данных (PostgreSQL)
-- Перед запуском создайте базу:  CREATE DATABASE chudo_obuv;
-- Запуск:  psql -U postgres -d chudo_obuv -f db/schema.sql
-- =====================================================================

DROP TABLE IF EXISTS order_items CASCADE;
DROP TABLE IF EXISTS orders CASCADE;
DROP TABLE IF EXISTS stock_items CASCADE;
DROP TABLE IF EXISTS sizes CASCADE;
DROP TABLE IF EXISTS products CASCADE;
DROP TABLE IF EXISTS users CASCADE;
DROP TABLE IF EXISTS roles CASCADE;

-- Роли: admin, manager, user
CREATE TABLE roles (
    id   SERIAL PRIMARY KEY,
    name VARCHAR(30) NOT NULL UNIQUE
);

-- Пользователи (вход по логину, без пароля)
CREATE TABLE users (
    id        SERIAL PRIMARY KEY,
    login     VARCHAR(50)  NOT NULL UNIQUE,
    full_name VARCHAR(150) NOT NULL,
    role_id   INTEGER      NOT NULL REFERENCES roles (id)
);

-- Модели обуви
CREATE TABLE products (
    id           SERIAL PRIMARY KEY,
    name         VARCHAR(150)   NOT NULL,
    category     VARCHAR(80)    NOT NULL,
    manufacturer VARCHAR(100)   NOT NULL,
    composition  VARCHAR(200)   NOT NULL,
    description  TEXT,
    price        NUMERIC(10, 2) NOT NULL CHECK (price > 0),
    image_path   VARCHAR(200)              -- имя файла в resources/images (может быть NULL)
);

-- Справочник размеров
CREATE TABLE sizes (
    id         SERIAL PRIMARY KEY,
    size_value NUMERIC(4, 1) NOT NULL UNIQUE CHECK (size_value > 0)
);

-- Остатки на складе: модель + размер -> количество пар
CREATE TABLE stock_items (
    id         SERIAL PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products (id) ON DELETE CASCADE,
    size_id    INTEGER NOT NULL REFERENCES sizes (id),
    quantity   INTEGER NOT NULL DEFAULT 0 CHECK (quantity >= 0),
    UNIQUE (product_id, size_id)
);

-- Заказы
CREATE TABLE orders (
    id         SERIAL PRIMARY KEY,
    user_id    INTEGER   NOT NULL REFERENCES users (id),
    order_date TIMESTAMP NOT NULL DEFAULT LOCALTIMESTAMP
);

-- Состав заказа; unit_price фиксирует цену на момент покупки
CREATE TABLE order_items (
    id         SERIAL PRIMARY KEY,
    order_id   INTEGER        NOT NULL REFERENCES orders (id) ON DELETE CASCADE,
    product_id INTEGER        NOT NULL REFERENCES products (id),
    size_id    INTEGER        NOT NULL REFERENCES sizes (id),
    quantity   INTEGER        NOT NULL CHECK (quantity > 0),
    unit_price NUMERIC(10, 2) NOT NULL CHECK (unit_price >= 0)
);

CREATE INDEX idx_order_items_product ON order_items (product_id);
CREATE INDEX idx_orders_date ON orders (order_date);

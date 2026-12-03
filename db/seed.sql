-- =====================================================================
-- Чудо Обувь: тестовые данные
-- Запуск после schema.sql:  psql -U postgres -d chudo_obuv -f db/seed.sql
-- =====================================================================

INSERT INTO roles (name) VALUES ('admin'), ('manager'), ('user');

INSERT INTO users (login, full_name, role_id) VALUES
    ('admin',    'Иванов Иван Иванович',      1),
    ('manager',  'Петрова Анна Сергеевна',    2),
    ('client1',  'Сидоров Павел Олегович',    3),
    ('client2',  'Кузнецова Мария Андреевна', 3);

INSERT INTO sizes (size_value) VALUES
    (36), (37), (38), (39), (40), (41), (42), (43), (44), (45), (46);

INSERT INTO products (name, category, manufacturer, composition, description, price, image_path) VALUES
    ('Urban Run',      'Кроссовки', 'СпортЛайн',     'Текстиль, резина',     'Лёгкие беговые кроссовки для города',        4990.00, 'urban_run.jpg'),
    ('Classic Oxford', 'Туфли',     'Элегант',       'Натуральная кожа',     'Классические мужские туфли оксфорды',        7490.00, 'classic_oxford.jpg'),
    ('Winter Trek',    'Ботинки',   'Северный путь', 'Кожа, мех, резина',    'Утеплённые ботинки для зимних прогулок',     8990.00, NULL),
    ('Summer Breeze',  'Сандалии',  'СпортЛайн',     'Экокожа, текстиль',    'Удобные летние сандалии',                    2990.00, NULL),
    ('Lady Step',      'Туфли',     'Элегант',       'Замша',                'Женские туфли на небольшом каблуке',         6290.00, NULL),
    ('Street Black',   'Кроссовки', 'Урбан',         'Кожзам, текстиль',     'Чёрные городские кроссовки на каждый день',  5590.00, NULL),
    ('Rain Guard',     'Ботинки',   'Северный путь', 'Резина',               'Непромокаемые резиновые ботинки',            3490.00, NULL),
    ('Home Comfort',   'Тапочки',   'Домашний уют',  'Войлок',               'Тёплые домашние тапочки',                    1290.00, NULL),
    ('Limited Gold',   'Туфли',     'Элегант',       'Кожа, металлик',       'Коллекционная модель, осталось мало пар',   12900.00, NULL),
    ('Trail Pro',      'Кроссовки', 'Урбан',         'Мембрана, резина',     'Трекинговые кроссовки, распродажа остатков', 9490.00, NULL);

-- Остатки: (id модели, размер, количество). Модели 9 и 10 -> не больше 3 пар (красная подсветка)
INSERT INTO stock_items (product_id, size_id, quantity)
SELECT v.product_id, s.id, v.quantity
FROM (VALUES
    (1, 40, 5), (1, 41, 6), (1, 42, 4), (1, 43, 3),
    (2, 38, 3), (2, 39, 4), (2, 40, 5),
    (3, 41, 2), (3, 42, 3), (3, 43, 2), (3, 44, 1),
    (4, 36, 2), (4, 37, 3), (4, 38, 4), (4, 39, 3),
    (5, 40, 3), (5, 41, 3), (5, 42, 3),
    (6, 42, 5), (6, 43, 5), (6, 44, 4), (6, 45, 2),
    (7, 37, 6), (7, 38, 6), (7, 39, 5),
    (8, 39, 2), (8, 40, 3), (8, 41, 4),
    (9, 38, 1), (9, 39, 1),
    (10, 43, 2), (10, 44, 1)
) AS v (product_id, size_value, quantity)
JOIN sizes s ON s.size_value = v.size_value;

-- Заказы. Даты считаются от текущей, чтобы скидка работала при любом запуске:
--   заказы 1, 2 - в ПРОШЛОМ месяце; заказ 3 - позапрошлый месяц; заказ 4 - сегодня.
INSERT INTO orders (user_id, order_date) VALUES
    (3, date_trunc('month', LOCALTIMESTAMP) - interval '10 days'),
    (4, date_trunc('month', LOCALTIMESTAMP) - interval '20 days'),
    (3, date_trunc('month', LOCALTIMESTAMP) - interval '45 days'),
    (4, LOCALTIMESTAMP);

-- Состав заказов. Цена фиксируется из текущей цены модели.
-- Модели 1, 2, 3, 5 заказывались в прошлом месяце -> скидки нет; остальные -> скидка 25%.
INSERT INTO order_items (order_id, product_id, size_id, quantity, unit_price)
SELECT v.order_id, v.product_id, s.id, v.quantity, p.price
FROM (VALUES
    (1, 1, 41, 1), (1, 3, 42, 1),
    (2, 2, 39, 1), (2, 5, 41, 2),
    (3, 6, 43, 1), (3, 7, 38, 2),
    (4, 8, 40, 1)
) AS v (order_id, product_id, size_value, quantity)
JOIN sizes s ON s.size_value = v.size_value
JOIN products p ON p.id = v.product_id;

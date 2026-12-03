"""Создаёт БД chudo_obuv и выполняет db/schema.sql и db/seed.sql (psql не нужен)."""
import psycopg2

from config import BASE_DIR, DB_CONFIG


def create_database_if_missing():
    """Подключается к служебной БД postgres и создаёт chudo_obuv, если её нет."""
    admin_config = dict(DB_CONFIG)
    admin_config["dbname"] = "postgres"
    connection = psycopg2.connect(**admin_config)
    # CREATE DATABASE нельзя выполнять внутри транзакции
    connection.autocommit = True
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1 FROM pg_database WHERE datname = %s", (DB_CONFIG["dbname"],))
            if cursor.fetchone() is None:
                cursor.execute(f'CREATE DATABASE "{DB_CONFIG["dbname"]}"')
                print("База данных создана.")
            else:
                print("База данных уже существует.")
    finally:
        connection.close()


def run_script(file_name):
    """Выполняет SQL-файл из папки db целиком."""
    sql_text = (BASE_DIR / "db" / file_name).read_text(encoding="utf-8")
    connection = psycopg2.connect(**DB_CONFIG)
    try:
        with connection.cursor() as cursor:
            cursor.execute(sql_text)
        connection.commit()
        print(f"{file_name}: выполнен.")
    except psycopg2.Error:
        connection.rollback()
        raise
    finally:
        connection.close()


def main():
    try:
        create_database_if_missing()
        run_script("schema.sql")
        run_script("seed.sql")
    except UnicodeDecodeError:
        # На русской Windows так выглядит ошибка входа: сервер ответил текстом в cp1251
        print("Ошибка подключения: скорее всего, неверный пароль postgres (проверьте файл .env).")
        return
    except Exception as error:
        print(f"Ошибка: {error}")
        return
    print("Готово. Запуск: start_windows.bat или python src/main.py")


if __name__ == "__main__":
    main()

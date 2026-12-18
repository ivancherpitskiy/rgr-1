import psycopg
from config import DB_CONFIG

with psycopg.connect(**DB_CONFIG, autocommit=True) as conn:
    # Перейменовуємо таблицю з кириличною "с" на повністю англійську
    conn.execute('ALTER TABLE public."сlient_register" RENAME TO client_register;')
    print("Таблицю успішно перейменовано на чисту латиницю!")
import time
import psycopg
from psycopg.errors import ForeignKeyViolation
from psycopg import Error
from config import DB_CONFIG

class DatabaseModel:
    def __init__(self):
        self.connection = None
        try:
            self.connection = psycopg.connect(**DB_CONFIG, autocommit=True)
        except Error as e:
            print(f"[ERROR] Помилка підключення до PostgreSQL: {e}")

    def check_connection(self) -> bool:
        return self.connection is not None and not self.connection.closed

    def close(self):
        if self.check_connection():
            self.connection.close()

    # ==========================================
    # CRUD для Клієнтів
    # ==========================================
    def get_clients(self):
        try:
            with self.connection.cursor() as cursor:
                cursor.execute('SELECT "Client_ID", "Full_Name", "Phone", "Email" FROM public.client_register ORDER BY "Client_ID" ASC;')
                return cursor.fetchall()
        except Error as e:
            print(f"[ERROR] Помилка отримання клієнтів: {e}")
            return []

    def add_client(self, full_name, phone, email):
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(
                    'INSERT INTO public.client_register ("Full_Name", "Phone", "Email") VALUES (%s, %s, %s);',
                    (full_name, phone, email)
                )
        except Error as e:
            print(f"[ERROR] Не вдалося додати клієнта: {e}")

    def delete_client(self, client_id):
        try:
            with self.connection.cursor() as cursor:
                cursor.execute('DELETE FROM public.client_register WHERE "Client_ID" = %s;', (client_id,))
                if cursor.rowcount == 0:
                    print(f"[WARN] Клієнта з ID {client_id} не знайдено.")
        except ForeignKeyViolation:
            print(f"[BLOCKED] Помилка цілісності: Неможливо видалити клієнта (ID: {client_id})!")
            print("          Причина: За цим клієнтом закріплені існуючі відправлення (посилки).")
        except Error as e:
            print(f"[ERROR] Помилка видалення клієнта: {e}")

    # ==========================================
    # CRUD для Відправлень
    # ==========================================
    def get_shipments(self):
        try:
            with self.connection.cursor() as cursor:
                cursor.execute('SELECT "Shipment_ID", "Weight", origin_address, destination_address, client_id FROM public.shipment_register ORDER BY "Shipment_ID" ASC;')
                return cursor.fetchall()
        except Error as e:
            print(f"[ERROR] Помилка отримання відправлень: {e}")
            return []

    def add_shipment(self, weight, origin, destination, client_id):
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(
                    'INSERT INTO public.shipment_register ("Weight", origin_address, destination_address, client_id) VALUES (%s, %s, %s, %s);',
                    (weight, origin, destination, client_id)
                )
        except ForeignKeyViolation:
            print(f"[BLOCKED] Неможливо створити відправлення: Клієнта з ID {client_id} не існує в базі!")
        except Error as e:
            print(f"[ERROR] Не вдалося додати відправлення: {e}")

    # ==========================================
    # ГЕНЕРАЦІЯ ДАНИХ
    # ==========================================
    def generate_mass_data(self, count):
        try:
            start_time = time.time()
            with self.connection.cursor() as cursor:
                sql = """
                WITH 
                sts AS (SELECT array_agg(status_id) as ids FROM public.status),
                shp AS (SELECT array_agg("Shipment_ID") as ids FROM public.shipment_register),
                cr  AS (SELECT array_agg("Courier_ID") as ids FROM public.courier_register),
                br  AS (SELECT array_agg(branch_id) as ids FROM public.branch)
                
                INSERT INTO public.tracking_history (transfer_date, status_id, shipment_id, courier_id, branch_id)
                SELECT 
                    timestamp '2026-01-01 00:00:00' + random() * (timestamp '2026-12-31 23:59:59' - timestamp '2026-01-01 00:00:00'),
                    sts.ids[floor(random() * array_length(sts.ids, 1) + 1)],
                    shp.ids[floor(random() * array_length(shp.ids, 1) + 1)],
                    cr.ids[floor(random() * array_length(cr.ids, 1) + 1)],
                    CASE WHEN random() > 0.5 THEN br.ids[floor(random() * array_length(br.ids, 1) + 1)] ELSE NULL END
                FROM generate_series(1, %s), sts, shp, cr, br;
                """
                cursor.execute(sql, (count,))
                elapsed = time.time() - start_time
                return elapsed
        except Error as e:
            print(f"[ERROR] Помилка генерації даних: {e}")
            return 0

    # ==========================================
    # АНАЛІТИКА (ПОШУК З ТАЙМЕРОМ)
    # ==========================================
    def search_shipments(self, min_weight, max_weight, address_keyword):
        """1. Пошук посилок: JOIN (shipments + clients), WHERE BETWEEN + ILIKE."""
        t_start = time.time()
        try:
            with self.connection.cursor() as cursor:
                sql = """
                SELECT s."Shipment_ID", s."Weight", s.origin_address, c."Full_Name"
                FROM public.shipment_register s
                JOIN public.client_register c ON s.client_id = c."Client_ID"
                WHERE s."Weight" BETWEEN %s AND %s
                  AND s.origin_address ILIKE %s
                LIMIT 50;
                """
                # ILIKE використовує % для пошуку частини тексту з будь-якого боку
                cursor.execute(sql, (min_weight, max_weight, f"%{address_keyword}%"))
                res = cursor.fetchall()
                elapsed_ms = (time.time() - t_start) * 1000
                return res, elapsed_ms
        except Error as e:
            print(f"[ERROR] Помилка пошуку посилок: {e}")
            return [], 0

    def search_tracking_by_date(self, start_date, end_date):
        """2. Пошук історії трекінгу: JOIN (tracking + status + courier), WHERE BETWEEN."""
        t_start = time.time()
        try:
            with self.connection.cursor() as cursor:
                sql = """
                SELECT t.transfer_date, s.name, c."Full_Name", t.shipment_id
                FROM public.tracking_history t
                JOIN public.status s ON t.status_id = s.status_id
                JOIN public.courier_register c ON t.courier_id = c."Courier_ID"
                WHERE t.transfer_date BETWEEN %s::timestamp AND %s::timestamp
                ORDER BY t.transfer_date DESC
                LIMIT 50;
                """
                cursor.execute(sql, (start_date, end_date))
                res = cursor.fetchall()
                elapsed_ms = (time.time() - t_start) * 1000
                return res, elapsed_ms
        except Error as e:
            print(f"[ERROR] Помилка пошуку трекінгу: {e}")
            return [], 0

    def get_courier_stats(self):
        """3. Статистика: JOIN (couriers + tracking), GROUP BY, COUNT."""
        t_start = time.time()
        try:
            with self.connection.cursor() as cursor:
                sql = """
                SELECT c."Courier_ID", c."Full_Name", COUNT(t.delivery_id) as total_deliveries
                FROM public.courier_register c
                LEFT JOIN public.tracking_history t ON c."Courier_ID" = t.courier_id
                GROUP BY c."Courier_ID", c."Full_Name"
                ORDER BY total_deliveries DESC;
                """
                cursor.execute(sql)
                res = cursor.fetchall()
                elapsed_ms = (time.time() - t_start) * 1000
                return res, elapsed_ms
        except Error as e:
            print(f"[ERROR] Помилка збору статистики: {e}")
            return [], 0



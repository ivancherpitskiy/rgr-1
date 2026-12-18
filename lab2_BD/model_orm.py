import time

from psycopg.errors import ForeignKeyViolation
from sqlalchemy import DateTime, cast, create_engine, func, select, text
from sqlalchemy.engine import URL
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import sessionmaker

from config import DB_CONFIG
from orm_models import Client, Courier, Shipment, Status, TrackingHistory


class DatabaseModelORM:
    def __init__(self):
        self.engine = None
        self.SessionLocal = None
        try:
            url = URL.create(
                drivername="postgresql+psycopg",
                username=DB_CONFIG["user"],
                password=DB_CONFIG["password"],
                host=DB_CONFIG["host"],
                port=int(DB_CONFIG["port"]),
                database=DB_CONFIG["dbname"],
            )
            self.engine = create_engine(url, echo=False)
            self.SessionLocal = sessionmaker(bind=self.engine)
            # Перевірка реального підключення
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
        except SQLAlchemyError as e:
            print(f"[ERROR] Помилка підключення до PostgreSQL (SQLAlchemy): {e}")
            self.engine = None

    def check_connection(self) -> bool:
        return self.engine is not None

    def close(self):
        if self.engine is not None:
            self.engine.dispose()
            self.engine = None

    # ==========================================
    # CRUD для Клієнтів (SQLAlchemy ORM)
    # ==========================================
    def get_clients(self):
        try:
            with self.SessionLocal() as session:
                stmt = select(Client).order_by(Client.client_id.asc())
                clients = session.scalars(stmt).all()
                return [(c.client_id, c.full_name, c.phone, c.email) for c in clients]
        except SQLAlchemyError as e:
            print(f"[ERROR] Помилка отримання клієнтів: {e}")
            return []

    def add_client(self, full_name, phone, email):
        with self.SessionLocal() as session:
            try:
                client = Client(full_name=full_name, phone=phone, email=email)
                session.add(client)
                session.commit()
            except SQLAlchemyError as e:
                session.rollback()
                print(f"[ERROR] Не вдалося додати клієнта: {e}")

    def update_client(self, client_id, full_name, phone, email):
        with self.SessionLocal() as session:
            try:
                client = session.get(Client, client_id)
                if client is None:
                    print(f"[WARN] Клієнта з ID {client_id} не знайдено.")
                    return False
                client.full_name = full_name
                client.phone = phone
                client.email = email
                session.commit()
                return True
            except SQLAlchemyError as e:
                session.rollback()
                print(f"[ERROR] Помилка оновлення клієнта: {e}")
                return False

    def delete_client(self, client_id):
        with self.SessionLocal() as session:
            try:
                client = session.get(Client, client_id)
                if client is None:
                    print(f"[WARN] Клієнта з ID {client_id} не знайдено.")
                    return
                session.delete(client)
                session.commit()
            except IntegrityError as e:
                session.rollback()
                if isinstance(e.orig, ForeignKeyViolation):
                    print(f"[BLOCKED] Помилка цілісності: Неможливо видалити клієнта (ID: {client_id})!")
                    print("          Причина: За цим клієнтом закріплені існуючі відправлення (посилки).")
                else:
                    print(f"[ERROR] Помилка цілісності даних: {e.orig}")
            except SQLAlchemyError as e:
                session.rollback()
                print(f"[ERROR] Помилка видалення клієнта: {e}")

    # ==========================================
    # CRUD для Відправлень (SQLAlchemy ORM)
    # ==========================================
    def get_shipments(self):
        try:
            with self.SessionLocal() as session:
                stmt = select(Shipment).order_by(Shipment.shipment_id.asc())
                shipments = session.scalars(stmt).all()
                return [
                    (s.shipment_id, s.weight, s.origin_address, s.destination_address, s.client_id)
                    for s in shipments
                ]
        except SQLAlchemyError as e:
            print(f"[ERROR] Помилка отримання відправлень: {e}")
            return []

    def add_shipment(self, weight, origin, destination, client_id):
        with self.SessionLocal() as session:
            try:
                shipment = Shipment(
                    weight=weight,
                    origin_address=origin,
                    destination_address=destination,
                    client_id=client_id,
                )
                session.add(shipment)
                session.commit()
            except IntegrityError as e:
                session.rollback()
                if isinstance(e.orig, ForeignKeyViolation):
                    print(f"[BLOCKED] Неможливо створити відправлення: Клієнта з ID {client_id} не існує в базі!")
                else:
                    print(f"[ERROR] Помилка цілісності даних: {e.orig}")
            except SQLAlchemyError as e:
                session.rollback()
                print(f"[ERROR] Не вдалося додати відправлення: {e}")

    # ==========================================
    # ГЕНЕРАЦІЯ ДАНИХ (залишається чистим SQL)
    # ==========================================
    def generate_mass_data(self, count):
        with self.SessionLocal() as session:
            try:
                start_time = time.time()
                sql = text("""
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
                FROM generate_series(1, :count), sts, shp, cr, br;
                """)
                session.execute(sql, {"count": count})
                session.commit()
                return time.time() - start_time
            except SQLAlchemyError as e:
                session.rollback()
                print(f"[ERROR] Помилка генерації даних: {e}")
                return 0

    # ==========================================
    # АНАЛІТИКА (ORM select + join + агрегування)
    # ==========================================
    def search_shipments(self, min_weight, max_weight, address_keyword):
        t_start = time.time()
        try:
            with self.SessionLocal() as session:
                stmt = (
                    select(
                        Shipment.shipment_id,
                        Shipment.weight,
                        Shipment.origin_address,
                        Client.full_name,
                    )
                    .join(Shipment.client)
                    .where(
                        Shipment.weight.between(min_weight, max_weight),
                        Shipment.origin_address.ilike(f"%{address_keyword}%"),
                    )
                    .limit(50)
                )
                res = session.execute(stmt).all()
                elapsed_ms = (time.time() - t_start) * 1000
                return res, elapsed_ms
        except SQLAlchemyError as e:
            print(f"[ERROR] Помилка пошуку посилок: {e}")
            return [], 0

    def search_tracking_by_date(self, start_date, end_date):
        t_start = time.time()
        try:
            with self.SessionLocal() as session:
                stmt = (
                    select(
                        TrackingHistory.transfer_date,
                        Status.name,
                        Courier.full_name,
                        TrackingHistory.shipment_id,
                    )
                    .join(TrackingHistory.status)
                    .join(TrackingHistory.courier)
                    .where(
                        TrackingHistory.transfer_date.between(
                            cast(start_date, DateTime),
                            cast(end_date, DateTime),
                        )
                    )
                    .order_by(TrackingHistory.transfer_date.desc())
                    .limit(50)
                )
                res = session.execute(stmt).all()
                elapsed_ms = (time.time() - t_start) * 1000
                return res, elapsed_ms
        except SQLAlchemyError as e:
            print(f"[ERROR] Помилка пошуку трекінгу: {e}")
            return [], 0

    def get_courier_stats(self):
        t_start = time.time()
        try:
            with self.SessionLocal() as session:
                stmt = (
                    select(
                        Courier.courier_id,
                        Courier.full_name,
                        func.count(TrackingHistory.delivery_id).label("total_deliveries"),
                    )
                    .outerjoin(Courier.tracking_events)
                    .group_by(Courier.courier_id, Courier.full_name)
                    .order_by(func.count(TrackingHistory.delivery_id).desc())
                )
                res = session.execute(stmt).all()
                elapsed_ms = (time.time() - t_start) * 1000
                return res, elapsed_ms
        except SQLAlchemyError as e:
            print(f"[ERROR] Помилка збору статистики: {e}")
            return [], 0
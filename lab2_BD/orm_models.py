from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from sqlalchemy import CHAR, DateTime, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Client(Base):
    __tablename__ = "client_register"
    __table_args__ = {"schema": "public"}

    client_id: Mapped[int] = mapped_column("Client_ID", Integer, primary_key=True, autoincrement=True)
    full_name: Mapped[str] = mapped_column("Full_Name", String(255), nullable=False)
    phone: Mapped[str] = mapped_column("Phone", String(32), nullable=False)
    email: Mapped[str] = mapped_column("Email", String(255), nullable=False)

shipments: Mapped[List["Shipment"]] = relationship(
        back_populates="client",
        passive_deletes="all",
    )

class VehicleType(Base):
    __tablename__ = "vehicle_type"
    __table_args__ = {"schema": "public"}

    vehicle_type_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False)

    # 1:M — один тип транспорту використовують багато кур'єрів
    couriers: Mapped[List["Courier"]] = relationship(back_populates="vehicle_type")


class Courier(Base):
    __tablename__ = "courier_register"
    __table_args__ = {"schema": "public"}

    courier_id: Mapped[int] = mapped_column("Courier_ID", Integer, primary_key=True, autoincrement=True)
    full_name: Mapped[str] = mapped_column("Full_Name", String(255), nullable=False)
    vehicle_type_id: Mapped[int] = mapped_column(
        "Vehicle_Type_ID",
        ForeignKey("public.vehicle_type.vehicle_type_id"),
        nullable=False,
    )

    vehicle_type: Mapped["VehicleType"] = relationship(back_populates="couriers")
    tracking_events: Mapped[List["TrackingHistory"]] = relationship(back_populates="courier")


class Status(Base):
    __tablename__ = "status"
    __table_args__ = {"schema": "public"}

    status_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(CHAR(50), nullable=False)

    tracking_events: Mapped[List["TrackingHistory"]] = relationship(back_populates="status")


class Branch(Base):
    __tablename__ = "branch"
    __table_args__ = {"schema": "public"}

    branch_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    address: Mapped[str] = mapped_column(CHAR(255), nullable=False)

    tracking_events: Mapped[List["TrackingHistory"]] = relationship(back_populates="branch")


class Shipment(Base):
    __tablename__ = "shipment_register"
    __table_args__ = {"schema": "public"}

    shipment_id: Mapped[int] = mapped_column("Shipment_ID", Integer, primary_key=True, autoincrement=True)
    weight: Mapped[Decimal] = mapped_column("Weight", Numeric(5, 2), nullable=False)
    origin_address: Mapped[str] = mapped_column(String(255), nullable=False)
    destination_address: Mapped[str] = mapped_column(String(255), nullable=False)
    client_id: Mapped[int] = mapped_column(
        ForeignKey("public.client_register.Client_ID"),
        nullable=False,
    )

    client: Mapped["Client"] = relationship(back_populates="shipments")
    tracking_events: Mapped[List["TrackingHistory"]] = relationship(back_populates="shipment")


class TrackingHistory(Base):
    __tablename__ = "tracking_history"
    __table_args__ = {"schema": "public"}

    delivery_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    transfer_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    status_id: Mapped[int] = mapped_column(ForeignKey("public.status.status_id"), nullable=False)
    shipment_id: Mapped[int] = mapped_column(
        ForeignKey("public.shipment_register.Shipment_ID"),
        nullable=False,
    )
    courier_id: Mapped[int] = mapped_column(
        ForeignKey("public.courier_register.Courier_ID"),
        nullable=False,
    )
    branch_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("public.branch.branch_id"),
        nullable=True,
    )

    status: Mapped["Status"] = relationship(back_populates="tracking_events")
    shipment: Mapped["Shipment"] = relationship(back_populates="tracking_events")
    courier: Mapped["Courier"] = relationship(back_populates="tracking_events")
    branch: Mapped[Optional["Branch"]] = relationship(back_populates="tracking_events")
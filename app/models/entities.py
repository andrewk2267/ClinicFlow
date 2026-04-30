from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Optional

from sqlalchemy import Date, DateTime, Enum as SqlEnum, ForeignKey, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class InvoiceStatus(str, Enum):
    draft = "draft"
    issued = "issued"
    paid = "paid"
    cancelled = "cancelled"


class TestStatus(str, Enum):
    requested = "requested"
    in_progress = "in_progress"
    completed = "completed"


class Outlet(Base):
    __tablename__ = "outlets"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    city: Mapped[str] = mapped_column(String(120))
    address: Mapped[str] = mapped_column(String(255))
    phone: Mapped[str] = mapped_column(String(30))
    active: Mapped[bool] = mapped_column(default=True)

    users: Mapped[list["User"]] = relationship(back_populates="outlet")
    patients: Mapped[list["Patient"]] = relationship(back_populates="outlet")
    doctors: Mapped[list["Doctor"]] = relationship(back_populates="outlet")
    invoices: Mapped[list["Invoice"]] = relationship(back_populates="outlet")
    tests: Mapped[list["DiagnosticOrder"]] = relationship(back_populates="outlet")


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(80), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str] = mapped_column(String(120))
    role: Mapped[str] = mapped_column(String(50), default="administrator")
    outlet_id: Mapped[int] = mapped_column(ForeignKey("outlets.id"))

    outlet: Mapped["Outlet"] = relationship(back_populates="users")


class Patient(Base):
    __tablename__ = "patients"

    id: Mapped[int] = mapped_column(primary_key=True)
    outlet_id: Mapped[int] = mapped_column(ForeignKey("outlets.id"))
    medical_record_no: Mapped[str] = mapped_column(String(30), unique=True)
    first_name: Mapped[str] = mapped_column(String(80))
    last_name: Mapped[str] = mapped_column(String(80))
    gender: Mapped[str] = mapped_column(String(20))
    date_of_birth: Mapped[date] = mapped_column(Date)
    phone: Mapped[str] = mapped_column(String(30))
    email: Mapped[str] = mapped_column(String(120))
    address: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    outlet: Mapped["Outlet"] = relationship(back_populates="patients")
    invoices: Mapped[list["Invoice"]] = relationship(back_populates="patient")
    tests: Mapped[list["DiagnosticOrder"]] = relationship(back_populates="patient")


class Doctor(Base):
    __tablename__ = "doctors"

    id: Mapped[int] = mapped_column(primary_key=True)
    outlet_id: Mapped[int] = mapped_column(ForeignKey("outlets.id"))
    full_name: Mapped[str] = mapped_column(String(120))
    specialty: Mapped[str] = mapped_column(String(120))
    license_no: Mapped[str] = mapped_column(String(80), unique=True)
    phone: Mapped[str] = mapped_column(String(30))
    email: Mapped[str] = mapped_column(String(120))
    active: Mapped[bool] = mapped_column(default=True)

    outlet: Mapped["Outlet"] = relationship(back_populates="doctors")
    invoices: Mapped[list["Invoice"]] = relationship(back_populates="doctor")
    tests: Mapped[list["DiagnosticOrder"]] = relationship(back_populates="doctor")


class Medicine(Base):
    __tablename__ = "medicines"

    id: Mapped[int] = mapped_column(primary_key=True)
    sku: Mapped[str] = mapped_column(String(50), unique=True)
    name: Mapped[str] = mapped_column(String(120))
    category: Mapped[str] = mapped_column(String(80))
    stock_quantity: Mapped[int] = mapped_column(default=0)
    reorder_level: Mapped[int] = mapped_column(default=0)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0)
    active: Mapped[bool] = mapped_column(default=True)

    invoice_items: Mapped[list["InvoiceItem"]] = relationship(back_populates="medicine")


class DiagnosticTest(Base):
    __tablename__ = "diagnostic_tests"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(30), unique=True)
    name: Mapped[str] = mapped_column(String(120))
    category: Mapped[str] = mapped_column(String(80))
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0)
    turnaround_hours: Mapped[int] = mapped_column(default=24)
    active: Mapped[bool] = mapped_column(default=True)

    orders: Mapped[list["DiagnosticOrder"]] = relationship(back_populates="test")


class DiagnosticOrder(Base):
    __tablename__ = "diagnostic_orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    outlet_id: Mapped[int] = mapped_column(ForeignKey("outlets.id"))
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"))
    doctor_id: Mapped[int] = mapped_column(ForeignKey("doctors.id"))
    test_id: Mapped[int] = mapped_column(ForeignKey("diagnostic_tests.id"))
    diagnosis_note: Mapped[str] = mapped_column(Text)
    status: Mapped[TestStatus] = mapped_column(SqlEnum(TestStatus), default=TestStatus.requested)
    requested_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    result_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    outlet: Mapped["Outlet"] = relationship(back_populates="tests")
    patient: Mapped["Patient"] = relationship(back_populates="tests")
    doctor: Mapped["Doctor"] = relationship(back_populates="tests")
    test: Mapped["DiagnosticTest"] = relationship(back_populates="orders")


class Invoice(Base):
    __tablename__ = "invoices"

    id: Mapped[int] = mapped_column(primary_key=True)
    outlet_id: Mapped[int] = mapped_column(ForeignKey("outlets.id"))
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"))
    doctor_id: Mapped[int] = mapped_column(ForeignKey("doctors.id"))
    invoice_number: Mapped[str] = mapped_column(String(30), unique=True)
    status: Mapped[InvoiceStatus] = mapped_column(SqlEnum(InvoiceStatus), default=InvoiceStatus.issued)
    issued_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    outlet: Mapped["Outlet"] = relationship(back_populates="invoices")
    patient: Mapped["Patient"] = relationship(back_populates="invoices")
    doctor: Mapped["Doctor"] = relationship(back_populates="invoices")
    items: Mapped[list["InvoiceItem"]] = relationship(back_populates="invoice", cascade="all, delete-orphan")


class InvoiceItem(Base):
    __tablename__ = "invoice_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    invoice_id: Mapped[int] = mapped_column(ForeignKey("invoices.id"))
    medicine_id: Mapped[Optional[int]] = mapped_column(ForeignKey("medicines.id"), nullable=True)
    description: Mapped[str] = mapped_column(String(255))
    quantity: Mapped[int] = mapped_column(default=1)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0)

    invoice: Mapped["Invoice"] = relationship(back_populates="items")
    medicine: Mapped["Medicine"] = relationship(back_populates="invoice_items")

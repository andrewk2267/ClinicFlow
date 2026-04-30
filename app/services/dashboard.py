from decimal import Decimal

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.entities import DiagnosticOrder, Invoice, InvoiceItem, Medicine, Outlet, Patient


def get_dashboard_metrics(db: Session) -> dict:
    revenue = db.query(func.coalesce(func.sum(InvoiceItem.quantity * InvoiceItem.unit_price), 0)).scalar() or Decimal("0.00")
    low_stock = db.query(Medicine).filter(Medicine.stock_quantity <= Medicine.reorder_level).count()
    return {
        "outlets": db.query(Outlet).count(),
        "patients": db.query(Patient).count(),
        "tests": db.query(DiagnosticOrder).count(),
        "invoices": db.query(Invoice).count(),
        "revenue": float(revenue),
        "low_stock": low_stock,
    }


def get_revenue_by_outlet(db: Session) -> list[dict]:
    rows = (
        db.query(
            Outlet.name,
            func.coalesce(func.sum(InvoiceItem.quantity * InvoiceItem.unit_price), 0).label("total"),
        )
        .join(Invoice, Invoice.outlet_id == Outlet.id)
        .join(InvoiceItem, InvoiceItem.invoice_id == Invoice.id)
        .group_by(Outlet.name)
        .order_by(Outlet.name.asc())
        .all()
    )
    return [{"outlet": name, "total": float(total)} for name, total in rows]

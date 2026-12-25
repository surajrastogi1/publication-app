import uuid
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload
from app.models.invoice import SalesInvoice


def get_by_id(db: Session, sales_invoice_id: uuid.UUID) -> SalesInvoice | None:
    stmt = (
        select(SalesInvoice)
        .options(selectinload(SalesInvoice.items))
        .where(SalesInvoice.id == sales_invoice_id)
    )
    return db.scalar(stmt)


def get_by_invoice_number(db: Session, invoice_number: str) -> SalesInvoice | None:
    stmt = select(SalesInvoice).where(SalesInvoice.invoice_number == invoice_number)
    return db.scalar(stmt)


def list_all(
    db: Session,
    *,
    distributor_id: uuid.UUID | None = None,
    purchase_invoice_id: uuid.UUID | None = None,
    skip: int = 0,
    limit: int = 50,
) -> list[SalesInvoice]:
    stmt = select(SalesInvoice).options(selectinload(SalesInvoice.items))
    if distributor_id:
        stmt = stmt.where(SalesInvoice.distributor_id == distributor_id)
    if purchase_invoice_id:
        stmt = stmt.where(SalesInvoice.purchase_invoice_id == purchase_invoice_id)
    stmt = stmt.order_by(SalesInvoice.created_at.desc()).offset(skip).limit(limit)
    return list(db.scalars(stmt).all())


def save(db: Session, invoice: SalesInvoice) -> SalesInvoice:
    db.add(invoice)
    db.commit()
    db.refresh(invoice)
    return invoice
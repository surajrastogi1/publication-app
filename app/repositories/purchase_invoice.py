import uuid
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload
from app.models.invoice import PurchaseInvoice


def get_by_id(db: Session, invoice_id: uuid.UUID) -> PurchaseInvoice | None:
    stmt = (
        select(PurchaseInvoice)
        .options(selectinload(PurchaseInvoice.items))
        .where(PurchaseInvoice.id == invoice_id)
    )
    return db.scalar(stmt)


def list_all(
    db: Session,
    *,
    publication_id: uuid.UUID | None = None,
    extraction_status: str | None = None,
    skip: int = 0,
    limit: int = 50,
) -> list[PurchaseInvoice]:
    stmt = select(PurchaseInvoice).options(selectinload(PurchaseInvoice.items))
    if publication_id:
        stmt = stmt.where(PurchaseInvoice.publication_id == publication_id)
    if extraction_status:
        stmt = stmt.where(PurchaseInvoice.extraction_status == extraction_status)
    stmt = stmt.order_by(PurchaseInvoice.created_at.desc()).offset(skip).limit(limit)
    return list(db.scalars(stmt).all())


def save(db: Session, invoice: PurchaseInvoice) -> PurchaseInvoice:
    db.add(invoice)
    db.commit()
    db.refresh(invoice)
    return invoice
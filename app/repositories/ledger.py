import uuid
from datetime import date
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.ledger import LedgerEntry, Payment


def create_payment(db: Session, payment: Payment) -> Payment:
    db.add(payment)
    db.flush()  # get payment.id without committing yet
    return payment


def get_payment_by_id(db: Session, payment_id: uuid.UUID) -> Payment | None:
    return db.get(Payment, payment_id)


def list_payments(
    db: Session,
    *,
    party_type: str | None = None,
    party_id: uuid.UUID | None = None,
    skip: int = 0,
    limit: int = 50,
) -> list[Payment]:
    stmt = select(Payment)
    if party_type:
        stmt = stmt.where(Payment.party_type == party_type)
    if party_id:
        stmt = stmt.where(Payment.party_id == party_id)
    stmt = stmt.order_by(Payment.payment_date.desc(), Payment.created_at.desc())
    return list(db.scalars(stmt.offset(skip).limit(limit)).all())


def create_entry(db: Session, entry: LedgerEntry) -> LedgerEntry:
    db.add(entry)
    db.flush()
    return entry


def get_entry_by_id(db: Session, entry_id: uuid.UUID) -> LedgerEntry | None:
    return db.get(LedgerEntry, entry_id)


def list_entries(
    db: Session,
    *,
    party_type: str,
    party_id: uuid.UUID,
    start_date: date | None = None,
    end_date: date | None = None,
) -> list[LedgerEntry]:
    stmt = select(LedgerEntry).where(
        LedgerEntry.party_type == party_type,
        LedgerEntry.party_id == party_id,
    )
    if start_date:
        stmt = stmt.where(LedgerEntry.transaction_date >= start_date)
    if end_date:
        stmt = stmt.where(LedgerEntry.transaction_date <= end_date)
    stmt = stmt.order_by(LedgerEntry.transaction_date.asc(), LedgerEntry.created_at.asc())
    return list(db.scalars(stmt).all())
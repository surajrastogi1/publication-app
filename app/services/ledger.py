import uuid
from datetime import date
from decimal import Decimal
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.ledger import LedgerEntry, Payment
from app.repositories import distributor as distributor_repo
from app.repositories import ledger as repo
from app.repositories import publication as pub_repo
from app.schemas.ledger import (
    LedgerAdjustmentCreate,
    LedgerEntryResponse,
    PartyLedgerSummary,
    PartyType,
    PaymentCreate,
)


def _ensure_party_exists(db: Session, party_type: str, party_id: uuid.UUID) -> None:
    if party_type == "publication":
        if not pub_repo.get_by_id(db, party_id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Publication not found",
            )
    elif party_type == "distributor":
        if not distributor_repo.get_by_id(db, party_id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Distributor not found",
            )


def record_payment(db: Session, payload: PaymentCreate) -> Payment:
    _ensure_party_exists(db, payload.party_type, payload.party_id)

    payment = Payment(
        party_type=payload.party_type,
        party_id=payload.party_id,
        amount=payload.amount,
        payment_date=payload.payment_date,
        payment_method=payload.payment_method,
        reference_number=payload.reference_number,
        notes=payload.notes,
    )
    repo.create_payment(db, payment)

    # Publication payment = DEBIT (reduces payable); Distributor payment = CREDIT (reduces receivable)
    debit = payload.amount if payload.party_type == "publication" else Decimal("0.00")
    credit = payload.amount if payload.party_type == "distributor" else Decimal("0.00")

    entry = LedgerEntry(
        party_type=payload.party_type,
        party_id=payload.party_id,
        transaction_type="payment",
        transaction_id=payment.id,
        debit=debit,
        credit=credit,
        transaction_date=payload.payment_date,
        description=f"Payment ({payload.payment_method or 'unspecified'})"
        + (f" Ref: {payload.reference_number}" if payload.reference_number else ""),
    )
    repo.create_entry(db, entry)

    db.commit()
    db.refresh(payment)
    return payment


def record_adjustment(db: Session, payload: LedgerAdjustmentCreate) -> LedgerEntry:
    _ensure_party_exists(db, payload.party_type, payload.party_id)
    if (payload.debit > 0 and payload.credit > 0) or (
        payload.debit == 0 and payload.credit == 0
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide either a positive debit OR a positive credit (not both or neither)",
        )

    entry = LedgerEntry(
        party_type=payload.party_type,
        party_id=payload.party_id,
        transaction_type="adjustment",
        transaction_id=uuid.uuid4(),
        debit=payload.debit,
        credit=payload.credit,
        transaction_date=payload.transaction_date,
        description=payload.description,
    )
    repo.create_entry(db, entry)
    db.commit()
    db.refresh(entry)
    return entry


def reverse_ledger_entry(
    db: Session, entry_id: uuid.UUID, reason: str
) -> LedgerEntry:
    original = repo.get_entry_by_id(db, entry_id)
    if not original:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ledger entry not found",
        )
    if original.transaction_type == "reversal":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot reverse a reversal entry",
        )

    reversal = LedgerEntry(
        party_type=original.party_type,
        party_id=original.party_id,
        transaction_type="reversal",
        transaction_id=original.id,
        debit=original.credit,   # swap debit & credit
        credit=original.debit,
        transaction_date=date.today(),
        description=f"Reversal of {original.id}: {reason}",
    )
    repo.create_entry(db, reversal)
    db.commit()
    db.refresh(reversal)
    return reversal


def get_party_ledger(
    db: Session,
    *,
    party_type: PartyType,
    party_id: uuid.UUID,
    start_date: date | None = None,
    end_date: date | None = None,
) -> PartyLedgerSummary:
    _ensure_party_exists(db, party_type, party_id)
    raw_entries = repo.list_entries(
        db,
        party_type=party_type,
        party_id=party_id,
        start_date=start_date,
        end_date=end_date,
    )

    total_debit = Decimal("0.00")
    total_credit = Decimal("0.00")
    running = Decimal("0.00")
    response_entries: list[LedgerEntryResponse] = []

    for e in raw_entries:
        total_debit += e.debit
        total_credit += e.credit
        if party_type == "publication":
            running += e.credit - e.debit
        else:
            running += e.debit - e.credit

        response_entries.append(
            LedgerEntryResponse(
                id=e.id,
                party_type=e.party_type,
                party_id=e.party_id,
                transaction_type=e.transaction_type,
                transaction_id=e.transaction_id,
                debit=e.debit,
                credit=e.credit,
                running_balance=running,
                transaction_date=e.transaction_date,
                description=e.description,
                created_at=e.created_at,
            )
        )

    return PartyLedgerSummary(
        party_type=party_type,
        party_id=party_id,
        total_debit=total_debit,
        total_credit=total_credit,
        current_balance=running,
        entries=response_entries,
    )


def list_payments(
    db: Session,
    *,
    party_type: PartyType | None = None,
    party_id: uuid.UUID | None = None,
    skip: int = 0,
    limit: int = 50,
) -> list[Payment]:
    return repo.list_payments(
        db, party_type=party_type, party_id=party_id, skip=skip, limit=limit
    )
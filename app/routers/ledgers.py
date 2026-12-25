import uuid
from datetime import date
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.dependencies.auth import get_current_user
from app.schemas.ledger import (
    LedgerAdjustmentCreate,
    PartyLedgerSummary,
    PartyType,
    PaymentCreate,
    PaymentResponse,
)
from app.services import ledger as service

router = APIRouter(
    prefix="/api/v1",
    tags=["Ledgers & Payments"],
    dependencies=[Depends(get_current_user)],
)


@router.post("/payments", response_model=PaymentResponse, status_code=status.HTTP_201_CREATED)
def record_payment(payload: PaymentCreate, db: Session = Depends(get_db)):
    return service.record_payment(db, payload)


@router.get("/payments", response_model=list[PaymentResponse])
def list_payments(
    party_type: PartyType | None = Query(None),
    party_id: uuid.UUID | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    return service.list_payments(
        db, party_type=party_type, party_id=party_id, skip=skip, limit=limit
    )


@router.post("/ledgers/adjustments", status_code=status.HTTP_201_CREATED)
def create_adjustment(payload: LedgerAdjustmentCreate, db: Session = Depends(get_db)):
    entry = service.record_adjustment(db, payload)
    return {
        "id": entry.id,
        "party_type": entry.party_type,
        "party_id": entry.party_id,
        "transaction_type": entry.transaction_type,
        "debit": entry.debit,
        "credit": entry.credit,
        "transaction_date": entry.transaction_date,
        "description": entry.description,
    }


@router.post("/ledgers/entries/{entry_id}/reverse", status_code=status.HTTP_201_CREATED)
def reverse_entry(
    entry_id: uuid.UUID,
    reason: str = Query(..., min_length=3, max_length=300),
    db: Session = Depends(get_db),
):
    reversal = service.reverse_ledger_entry(db, entry_id, reason)
    return {
        "id": reversal.id,
        "reversed_entry_id": entry_id,
        "debit": reversal.debit,
        "credit": reversal.credit,
        "transaction_date": reversal.transaction_date,
        "description": reversal.description,
    }


@router.get("/ledgers/publications/{publication_id}", response_model=PartyLedgerSummary)
def get_publication_ledger(
    publication_id: uuid.UUID,
    start_date: date | None = Query(None),
    end_date: date | None = Query(None),
    db: Session = Depends(get_db),
):
    return service.get_party_ledger(
        db,
        party_type="publication",
        party_id=publication_id,
        start_date=start_date,
        end_date=end_date,
    )


@router.get("/ledgers/distributors/{distributor_id}", response_model=PartyLedgerSummary)
def get_distributor_ledger(
    distributor_id: uuid.UUID,
    start_date: date | None = Query(None),
    end_date: date | None = Query(None),
    db: Session = Depends(get_db),
):
    return service.get_party_ledger(
        db,
        party_type="distributor",
        party_id=distributor_id,
        start_date=start_date,
        end_date=end_date,
    )
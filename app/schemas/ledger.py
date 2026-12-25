import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

PartyType = Literal["publication", "distributor"]
PaymentMethod = Literal["cash", "upi", "neft", "rtgs", "cheque", "bank_transfer"]


class PaymentCreate(BaseModel):
    party_type: PartyType
    party_id: uuid.UUID
    amount: Decimal = Field(..., gt=0)
    payment_date: date = Field(default_factory=date.today)
    payment_method: PaymentMethod | None = None
    reference_number: str | None = Field(None, max_length=100)
    notes: str | None = None


class PaymentResponse(BaseModel):
    id: uuid.UUID
    party_type: str
    party_id: uuid.UUID
    amount: Decimal
    payment_date: date
    payment_method: str | None
    reference_number: str | None
    notes: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class LedgerAdjustmentCreate(BaseModel):
    party_type: PartyType
    party_id: uuid.UUID
    debit: Decimal = Field(default=Decimal("0.00"), ge=0)
    credit: Decimal = Field(default=Decimal("0.00"), ge=0)
    transaction_date: date = Field(default_factory=date.today)
    description: str = Field(..., min_length=3, max_length=500)


class LedgerEntryResponse(BaseModel):
    id: uuid.UUID
    party_type: str
    party_id: uuid.UUID
    transaction_type: str
    transaction_id: uuid.UUID
    debit: Decimal
    credit: Decimal
    running_balance: Decimal
    transaction_date: date
    description: str | None
    created_at: datetime


class PartyLedgerSummary(BaseModel):
    party_type: PartyType
    party_id: uuid.UUID
    total_debit: Decimal
    total_credit: Decimal
    current_balance: Decimal
    entries: list[LedgerEntryResponse]
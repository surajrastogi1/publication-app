import uuid
from datetime import date, datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field


class PurchaseInvoiceItemInput(BaseModel):
    book_name: str = Field(..., min_length=1, max_length=255)
    isbn: str | None = Field(None, max_length=32)
    quantity: int = Field(..., gt=0)
    mrp: Decimal = Field(..., ge=0)
    discount_percent: Decimal = Field(default=Decimal("0.00"), ge=0, le=100)
    net_unit_price: Decimal | None = Field(None, ge=0)
    line_total: Decimal | None = Field(None, ge=0)


class PurchaseInvoiceItemResponse(BaseModel):
    id: uuid.UUID
    book_name: str
    isbn: str | None
    quantity: int
    mrp: Decimal
    discount_percent: Decimal
    net_unit_price: Decimal
    line_total: Decimal

    model_config = ConfigDict(from_attributes=True)


class ExtractInvoiceRequest(BaseModel):
    document_id: uuid.UUID
    publication_id: uuid.UUID


class PurchaseInvoiceReviewUpdate(BaseModel):
    invoice_number: str | None = Field(None, min_length=1, max_length=100)
    invoice_date: date | None = None
    tax_amount: Decimal | None = Field(None, ge=0)
    notes: str | None = None
    mark_confirmed: bool = False
    items: list[PurchaseInvoiceItemInput] | None = None


class PurchaseInvoiceResponse(BaseModel):
    id: uuid.UUID
    publication_id: uuid.UUID
    document_id: uuid.UUID | None
    invoice_number: str
    invoice_date: date | None
    subtotal: Decimal
    total_discount: Decimal
    tax_amount: Decimal
    total_amount: Decimal
    extraction_status: str
    notes: str | None
    created_at: datetime
    updated_at: datetime
    items: list[PurchaseInvoiceItemResponse] = []

    model_config = ConfigDict(from_attributes=True)

class ExtractInvoiceRequest(BaseModel):
    document_id: uuid.UUID
    publication_id: uuid.UUID | None = None


class PurchaseInvoiceResponse(BaseModel):
    id: uuid.UUID
    publication_id: uuid.UUID
    extracted_publication_name: str | None = None
    document_id: uuid.UUID | None
    invoice_number: str
    invoice_date: date | None
    subtotal: Decimal
    total_discount: Decimal
    tax_amount: Decimal
    total_amount: Decimal
    extraction_status: str
    notes: str | None
    created_at: datetime
    updated_at: datetime
    items: list[PurchaseInvoiceItemResponse] = []

    model_config = ConfigDict(from_attributes=True)
import uuid
from datetime import date, datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field


class ItemDiscountOverride(BaseModel):
    purchase_invoice_item_id: uuid.UUID
    discount_percent: Decimal = Field(..., ge=0, le=100)


class DiscountCalculationRequest(BaseModel):
    purchase_invoice_id: uuid.UUID
    applied_discount_percent: Decimal = Field(..., ge=0, le=100)
    tax_amount: Decimal = Field(default=Decimal("0.00"), ge=0)
    item_overrides: list[ItemDiscountOverride] = Field(default_factory=list)


class SalesInvoiceCreateRequest(DiscountCalculationRequest):
    distributor_id: uuid.UUID
    series_id: uuid.UUID | None = None
    invoice_number: str = Field(..., min_length=1, max_length=100)
    invoice_date: date = Field(default_factory=date.today)
    notes: str | None = None


class CalculatedItemPreview(BaseModel):
    purchase_invoice_item_id: uuid.UUID
    book_name: str
    isbn: str | None
    quantity: int
    mrp: Decimal
    original_discount_percent: Decimal
    original_line_total: Decimal
    distributor_discount_percent: Decimal
    net_unit_price: Decimal
    line_total: Decimal
    line_margin: Decimal


class DiscountCalculationResponse(BaseModel):
    purchase_invoice_id: uuid.UUID
    applied_discount_percent: Decimal
    purchase_total: Decimal
    subtotal: Decimal
    tax_amount: Decimal
    total_amount: Decimal
    gross_margin: Decimal
    items: list[CalculatedItemPreview]


class SalesInvoiceItemResponse(BaseModel):
    id: uuid.UUID
    book_name: str
    isbn: str | None
    quantity: int
    mrp: Decimal
    discount_percent: Decimal
    net_unit_price: Decimal
    line_total: Decimal

    model_config = ConfigDict(from_attributes=True)


class SalesInvoiceResponse(BaseModel):
    id: uuid.UUID
    purchase_invoice_id: uuid.UUID
    distributor_id: uuid.UUID
    series_id: uuid.UUID | None
    document_id: uuid.UUID | None
    invoice_number: str
    invoice_date: date
    applied_discount_percent: Decimal
    subtotal: Decimal
    tax_amount: Decimal
    total_amount: Decimal
    gross_margin: Decimal
    notes: str | None
    created_at: datetime
    updated_at: datetime
    items: list[SalesInvoiceItemResponse] = []

    model_config = ConfigDict(from_attributes=True)
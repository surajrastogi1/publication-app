import uuid
from datetime import date
from decimal import Decimal
from pydantic import BaseModel


class DashboardKPIResponse(BaseModel):
    start_date: date | None
    end_date: date | None
    total_purchases: Decimal
    total_sales: Decimal
    total_gross_margin: Decimal
    purchase_invoice_count: int
    sales_invoice_count: int
    total_receivables: Decimal   # money distributors owe you
    total_payables: Decimal      # money you owe publications
    payments_received: Decimal
    payments_made: Decimal


class PartyBalanceRow(BaseModel):
    party_id: uuid.UUID
    party_name: str
    total_debit: Decimal
    total_credit: Decimal
    balance: Decimal


class ProfitByPartyRow(BaseModel):
    distributor_id: uuid.UUID
    distributor_name: str
    invoice_count: int
    total_sales: Decimal
    total_margin: Decimal
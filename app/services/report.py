from datetime import date
from decimal import Decimal
from sqlalchemy.orm import Session

from app.repositories import report as repo
from app.schemas.report import (
    DashboardKPIResponse,
    PartyBalanceRow,
    ProfitByPartyRow,
)


def get_dashboard_kpis(
    db: Session,
    *,
    start_date: date | None = None,
    end_date: date | None = None,
) -> DashboardKPIResponse:
    inv = repo.get_invoice_totals(db, start_date=start_date, end_date=end_date)
    pay = repo.get_payment_totals(db, start_date=start_date, end_date=end_date)

    receivables = sum(
        (r["balance"] for r in repo.get_party_balances(db, "distributor")),
        Decimal("0.00"),
    )
    payables = sum(
        (r["balance"] for r in repo.get_party_balances(db, "publication")),
        Decimal("0.00"),
    )

    return DashboardKPIResponse(
        start_date=start_date,
        end_date=end_date,
        total_purchases=inv["total_purchases"],
        total_sales=inv["total_sales"],
        total_gross_margin=inv["total_gross_margin"],
        purchase_invoice_count=inv["purchase_invoice_count"],
        sales_invoice_count=inv["sales_invoice_count"],
        total_receivables=receivables,
        total_payables=payables,
        payments_received=pay["payments_received"],
        payments_made=pay["payments_made"],
    )


def get_receivables(db: Session) -> list[PartyBalanceRow]:
    return [PartyBalanceRow(**r) for r in repo.get_party_balances(db, "distributor")]


def get_payables(db: Session) -> list[PartyBalanceRow]:
    return [PartyBalanceRow(**r) for r in repo.get_party_balances(db, "publication")]


def get_profit_report(
    db: Session,
    *,
    start_date: date | None = None,
    end_date: date | None = None,
) -> list[ProfitByPartyRow]:
    rows = repo.get_profit_by_distributor(db, start_date=start_date, end_date=end_date)
    return [ProfitByPartyRow(**r) for r in rows]
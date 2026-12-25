import uuid
from datetime import date
from decimal import Decimal
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.distributor import Distributor
from app.models.invoice import PurchaseInvoice, SalesInvoice
from app.models.ledger import LedgerEntry, Payment
from app.models.publication import Publication


def get_invoice_totals(
    db: Session,
    *,
    start_date: date | None = None,
    end_date: date | None = None,
) -> dict:
    # Confirmed purchases
    p_stmt = select(
        func.coalesce(func.sum(PurchaseInvoice.total_amount), Decimal("0.00")),
        func.count(PurchaseInvoice.id),
    ).where(PurchaseInvoice.extraction_status == "confirmed")
    if start_date:
        p_stmt = p_stmt.where(PurchaseInvoice.invoice_date >= start_date)
    if end_date:
        p_stmt = p_stmt.where(PurchaseInvoice.invoice_date <= end_date)
    total_purchases, purchase_count = db.execute(p_stmt).one()

    # Sales & margin
    s_stmt = select(
        func.coalesce(func.sum(SalesInvoice.total_amount), Decimal("0.00")),
        func.coalesce(func.sum(SalesInvoice.gross_margin), Decimal("0.00")),
        func.count(SalesInvoice.id),
    )
    if start_date:
        s_stmt = s_stmt.where(SalesInvoice.invoice_date >= start_date)
    if end_date:
        s_stmt = s_stmt.where(SalesInvoice.invoice_date <= end_date)
    total_sales, total_margin, sales_count = db.execute(s_stmt).one()

    return {
        "total_purchases": total_purchases,
        "purchase_invoice_count": purchase_count,
        "total_sales": total_sales,
        "total_gross_margin": total_margin,
        "sales_invoice_count": sales_count,
    }


def get_payment_totals(
    db: Session,
    *,
    start_date: date | None = None,
    end_date: date | None = None,
) -> dict:
    def _sum_for(party_type: str) -> Decimal:
        stmt = select(func.coalesce(func.sum(Payment.amount), Decimal("0.00"))).where(
            Payment.party_type == party_type
        )
        if start_date:
            stmt = stmt.where(Payment.payment_date >= start_date)
        if end_date:
            stmt = stmt.where(Payment.payment_date <= end_date)
        return db.scalar(stmt) or Decimal("0.00")

    return {
        "payments_received": _sum_for("distributor"),
        "payments_made": _sum_for("publication"),
    }


def get_party_balances(
    db: Session, party_type: str
) -> list[dict]:
    """Return outstanding balances grouped by party."""
    model = Publication if party_type == "publication" else Distributor
    stmt = (
        select(
            LedgerEntry.party_id,
            model.name.label("party_name"),
            func.coalesce(func.sum(LedgerEntry.debit), Decimal("0.00")).label("total_debit"),
            func.coalesce(func.sum(LedgerEntry.credit), Decimal("0.00")).label("total_credit"),
        )
        .join(model, model.id == LedgerEntry.party_id)
        .where(LedgerEntry.party_type == party_type)
        .group_by(LedgerEntry.party_id, model.name)
    )

    rows = []
    for r in db.execute(stmt).all():
        balance = (
            r.total_credit - r.total_debit
            if party_type == "publication"
            else r.total_debit - r.total_credit
        )
        rows.append(
            {
                "party_id": r.party_id,
                "party_name": r.party_name,
                "total_debit": r.total_debit,
                "total_credit": r.total_credit,
                "balance": balance,
            }
        )
    # Highest outstanding balance first
    rows.sort(key=lambda x: x["balance"], reverse=True)
    return rows


def get_profit_by_distributor(
    db: Session,
    *,
    start_date: date | None = None,
    end_date: date | None = None,
) -> list[dict]:
    stmt = (
        select(
            SalesInvoice.distributor_id,
            Distributor.name.label("distributor_name"),
            func.count(SalesInvoice.id).label("invoice_count"),
            func.coalesce(func.sum(SalesInvoice.total_amount), Decimal("0.00")).label("total_sales"),
            func.coalesce(func.sum(SalesInvoice.gross_margin), Decimal("0.00")).label("total_margin"),
        )
        .join(Distributor, Distributor.id == SalesInvoice.distributor_id)
        .group_by(SalesInvoice.distributor_id, Distributor.name)
    )
    if start_date:
        stmt = stmt.where(SalesInvoice.invoice_date >= start_date)
    if end_date:
        stmt = stmt.where(SalesInvoice.invoice_date <= end_date)

    rows = [
        {
            "distributor_id": r.distributor_id,
            "distributor_name": r.distributor_name,
            "invoice_count": r.invoice_count,
            "total_sales": r.total_sales,
            "total_margin": r.total_margin,
        }
        for r in db.execute(stmt).all()
    ]
    rows.sort(key=lambda x: x["total_margin"], reverse=True)
    return rows
from datetime import date
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.dependencies.auth import get_current_user
from app.schemas.report import (
    DashboardKPIResponse,
    PartyBalanceRow,
    ProfitByPartyRow,
)
from app.services import report as service

router = APIRouter(
    prefix="/api/v1/reports",
    tags=["Dashboard & Reports"],
    dependencies=[Depends(get_current_user)],
)


@router.get("/dashboard", response_model=DashboardKPIResponse)
def dashboard_kpis(
    start_date: date | None = Query(None),
    end_date: date | None = Query(None),
    db: Session = Depends(get_db),
):
    return service.get_dashboard_kpis(db, start_date=start_date, end_date=end_date)


@router.get("/receivables", response_model=list[PartyBalanceRow])
def distributor_receivables(db: Session = Depends(get_db)):
    return service.get_receivables(db)


@router.get("/payables", response_model=list[PartyBalanceRow])
def publication_payables(db: Session = Depends(get_db)):
    return service.get_payables(db)


@router.get("/profit-by-distributor", response_model=list[ProfitByPartyRow])
def profit_by_distributor(
    start_date: date | None = Query(None),
    end_date: date | None = Query(None),
    db: Session = Depends(get_db),
):
    return service.get_profit_report(db, start_date=start_date, end_date=end_date)
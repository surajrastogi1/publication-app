from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.core.config import settings
from app.db.database import get_db
from app.routers import auth,publications,distributors,series,documents,purchase_invoices,sales_invoices,ledgers,reports

app = FastAPI(title=settings.APP_NAME)

app.include_router(auth.router)
app.include_router(publications.router)
app.include_router(distributors.router)
app.include_router(series.router)
app.include_router(documents.router)
app.include_router(purchase_invoices.router)
app.include_router(sales_invoices.router)
app.include_router(ledgers.router)
app.include_router(reports.router)


@app.get("/health", tags=["Health"])
def health_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        return {"status": "ok", "database": "connected"}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"DB error: {exc}")
import uuid
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.dependencies.auth import get_current_user
from app.schemas.purchase_invoice import (
    ExtractInvoiceRequest,
    PurchaseInvoiceResponse,
    PurchaseInvoiceReviewUpdate,
)
from app.services import purchase_invoice as service

router = APIRouter(
    prefix="/api/v1/purchase-invoices",
    tags=["Purchase Invoices"],
    dependencies=[Depends(get_current_user)],
)


@router.post(
    "/extract",
    response_model=PurchaseInvoiceResponse,
    status_code=status.HTTP_201_CREATED,
)
def extract_invoice(
    payload: ExtractInvoiceRequest, db: Session = Depends(get_db)
):
    return service.extract_purchase_invoice(db, payload)


@router.get("", response_model=list[PurchaseInvoiceResponse])
def list_invoices(
    publication_id: uuid.UUID | None = Query(None),
    extraction_status: str | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    return service.list_purchase_invoices(
        db,
        publication_id=publication_id,
        extraction_status=extraction_status,
        skip=skip,
        limit=limit,
    )


@router.get("/{invoice_id}", response_model=PurchaseInvoiceResponse)
def get_invoice(invoice_id: uuid.UUID, db: Session = Depends(get_db)):
    return service.get_purchase_invoice(db, invoice_id)


@router.patch("/{invoice_id}/review", response_model=PurchaseInvoiceResponse)
def review_invoice(
    invoice_id: uuid.UUID,
    payload: PurchaseInvoiceReviewUpdate,
    db: Session = Depends(get_db),
):
    return service.review_purchase_invoice(db, invoice_id, payload)
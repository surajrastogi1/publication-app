import uuid
from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.dependencies.auth import get_current_user
from app.schemas.sales_invoice import (
    DiscountCalculationRequest,
    DiscountCalculationResponse,
    SalesInvoiceCreateRequest,
    SalesInvoiceResponse,
)
from app.services import sales_invoice as service

router = APIRouter(
    prefix="/api/v1/sales-invoices",
    tags=["Sales Invoices"],
    dependencies=[Depends(get_current_user)],
)


@router.post("/calculate", response_model=DiscountCalculationResponse)
def calculate_discount_preview(
    payload: DiscountCalculationRequest, db: Session = Depends(get_db)
):
    return service.preview_discount(db, payload)


@router.post(
    "",
    response_model=SalesInvoiceResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_sales_invoice(
    payload: SalesInvoiceCreateRequest, db: Session = Depends(get_db)
):
    return service.create_sales_invoice(db, payload)


@router.get("", response_model=list[SalesInvoiceResponse])
def list_sales_invoices(
    distributor_id: uuid.UUID | None = Query(None),
    purchase_invoice_id: uuid.UUID | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    return service.list_sales_invoices(
        db,
        distributor_id=distributor_id,
        purchase_invoice_id=purchase_invoice_id,
        skip=skip,
        limit=limit,
    )


@router.get("/{sales_invoice_id}", response_model=SalesInvoiceResponse)
def get_sales_invoice(
    sales_invoice_id: uuid.UUID, db: Session = Depends(get_db)
):
    return service.get_sales_invoice(db, sales_invoice_id)

@router.post("/{sales_invoice_id}/generate-pdf", response_model=SalesInvoiceResponse)
def generate_sales_invoice_pdf_endpoint(
    sales_invoice_id: uuid.UUID, db: Session = Depends(get_db)
):
    sales_invoice, _, _ = service.generate_and_attach_pdf(db, sales_invoice_id)
    return sales_invoice


@router.get("/{sales_invoice_id}/pdf")
def download_sales_invoice_pdf(
    sales_invoice_id: uuid.UUID, db: Session = Depends(get_db)
):
    path, file_name = service.get_sales_invoice_pdf(db, sales_invoice_id)
    return FileResponse(
        path=path,
        media_type="application/pdf",
        filename=file_name,
    )
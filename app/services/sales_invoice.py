import uuid
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from pathlib import Path

from app.models.invoice import SalesInvoice, SalesInvoiceItem
from app.repositories import distributor as distributor_repo
from app.repositories import purchase_invoice as purchase_repo
from app.repositories import sales_invoice as repo
from app.repositories import series as series_repo
from app.schemas.sales_invoice import (
    DiscountCalculationRequest,
    DiscountCalculationResponse,
    SalesInvoiceCreateRequest,
)
from app.services.discount import calculate_distributor_pricing
from app.repositories import document as doc_repo
from app.repositories import publication as pub_repo
from app.services.pdf_generator import generate_sales_invoice_pdf
from app.services.storage import delete_file_if_exists

def preview_discount(
    db: Session, payload: DiscountCalculationRequest
) -> DiscountCalculationResponse:
    purchase = purchase_repo.get_by_id(db, payload.purchase_invoice_id)
    if not purchase:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Purchase invoice not found",
        )
    if not purchase.items:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Purchase invoice has no line items",
        )

    return calculate_distributor_pricing(
        purchase,
        applied_discount_percent=payload.applied_discount_percent,
        tax_amount=payload.tax_amount,
        item_overrides=payload.item_overrides,
    )


def create_sales_invoice(
    db: Session, payload: SalesInvoiceCreateRequest
) -> SalesInvoice:
    purchase = purchase_repo.get_by_id(db, payload.purchase_invoice_id)
    if not purchase:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Purchase invoice not found",
        )
    if purchase.extraction_status != "confirmed":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Confirm the purchase invoice before generating a sales invoice",
        )
    if not distributor_repo.get_by_id(db, payload.distributor_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Distributor not found",
        )
    if payload.series_id and not series_repo.get_by_id(db, payload.series_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Series not found",
        )
    if repo.get_by_invoice_number(db, payload.invoice_number):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Sales invoice number '{payload.invoice_number}' already exists",
        )

    calc = calculate_distributor_pricing(
        purchase,
        applied_discount_percent=payload.applied_discount_percent,
        tax_amount=payload.tax_amount,
        item_overrides=payload.item_overrides,
    )

    sales_invoice = SalesInvoice(
        purchase_invoice_id=purchase.id,
        distributor_id=payload.distributor_id,
        series_id=payload.series_id,
        invoice_number=payload.invoice_number,
        invoice_date=payload.invoice_date,
        applied_discount_percent=payload.applied_discount_percent,
        subtotal=calc.subtotal,
        tax_amount=calc.tax_amount,
        total_amount=calc.total_amount,
        gross_margin=calc.gross_margin,
        notes=payload.notes,
    )

    for item in calc.items:
        sales_invoice.items.append(
            SalesInvoiceItem(
                book_name=item.book_name,
                isbn=item.isbn,
                quantity=item.quantity,
                mrp=item.mrp,
                discount_percent=item.distributor_discount_percent,
                net_unit_price=item.net_unit_price,
                line_total=item.line_total,
            )
        )

    return repo.save(db, sales_invoice)


def get_sales_invoice(db: Session, sales_invoice_id: uuid.UUID) -> SalesInvoice:
    invoice = repo.get_by_id(db, sales_invoice_id)
    if not invoice:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Sales invoice not found",
        )
    return invoice


def list_sales_invoices(
    db: Session,
    *,
    distributor_id: uuid.UUID | None = None,
    purchase_invoice_id: uuid.UUID | None = None,
    skip: int = 0,
    limit: int = 50,
) -> list[SalesInvoice]:
    return repo.list_all(
        db,
        distributor_id=distributor_id,
        purchase_invoice_id=purchase_invoice_id,
        skip=skip,
        limit=limit,
    )

def generate_and_attach_pdf(
    db: Session, sales_invoice_id: uuid.UUID
) -> tuple[SalesInvoice, Path, str]:
    sales_invoice = get_sales_invoice(db, sales_invoice_id)
    distributor = distributor_repo.get_by_id(db, sales_invoice.distributor_id)
    if not distributor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Distributor not found",
        )
    purchase = purchase_repo.get_by_id(db, sales_invoice.purchase_invoice_id)
    publication = pub_repo.get_by_id(db, purchase.publication_id) if purchase else None

    storage_path, file_size, display_name = generate_sales_invoice_pdf(
        sales_invoice,
        distributor=distributor,
        purchase_invoice=purchase,
        publication=publication,
    )
    try:
        document = doc_repo.create(
            db,
            file_name=display_name,
            storage_path=storage_path,
            mime_type="application/pdf",
            file_size_bytes=file_size,
            document_type="sales_pdf",
        )
        sales_invoice.document_id = document.id
        repo.save(db, sales_invoice)
    except Exception:
        delete_file_if_exists(storage_path)
        raise

    return sales_invoice, Path(storage_path), display_name


def get_sales_invoice_pdf(
    db: Session, sales_invoice_id: uuid.UUID
) -> tuple[Path, str]:
    sales_invoice = get_sales_invoice(db, sales_invoice_id)
    if not sales_invoice.document_id:
        # Auto-generate on first download if not generated yet
        _, path, file_name = generate_and_attach_pdf(db, sales_invoice_id)
        return path, file_name

    document = doc_repo.get_by_id(db, sales_invoice.document_id)
    if not document or not Path(document.storage_path).exists():
        # Regenerate if missing from disk
        _, path, file_name = generate_and_attach_pdf(db, sales_invoice_id)
        return path, file_name

    return Path(document.storage_path), document.file_name
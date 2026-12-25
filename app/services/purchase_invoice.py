import uuid
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.invoice import PurchaseInvoice, PurchaseInvoiceItem
from app.repositories import document as doc_repo
from app.repositories import publication as pub_repo
from app.repositories import purchase_invoice as repo
from app.schemas.purchase_invoice import (
    ExtractInvoiceRequest,
    PurchaseInvoiceReviewUpdate,
)
from app.services.pdf_extractor import extract_invoice_from_pdf


def _recalculate_totals(invoice: PurchaseInvoice) -> None:
    subtotal = Decimal("0.00")
    total_discount = Decimal("0.00")
    net_sum = Decimal("0.00")

    for item in invoice.items:
        gross_line = (item.mrp * item.quantity).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        subtotal += gross_line
        net_sum += item.line_total
        total_discount += gross_line - item.line_total

    invoice.subtotal = subtotal
    invoice.total_discount = total_discount
    invoice.total_amount = (net_sum + invoice.tax_amount).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )


def extract_purchase_invoice(
    db: Session, payload: ExtractInvoiceRequest
) -> PurchaseInvoice:
    document = doc_repo.get_by_id(db, payload.document_id)
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )
    pdf_path = Path(document.storage_path)
    if not pdf_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="PDF file is missing from storage",
        )

    extracted = extract_invoice_from_pdf(pdf_path)
    extracted_pub_name = extracted.get("publication_name")

    # Resolve publication_id: explicit payload > match extracted name
    publication_id = payload.publication_id
    if publication_id is not None:
        if not pub_repo.get_by_id(db, publication_id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Publication not found",
            )
    elif extracted_pub_name:
        matched = pub_repo.get_by_name(db, extracted_pub_name)
        if not matched:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Extracted publication '{extracted_pub_name}' was not found "
                    "in your publications list. Create it first or pass publication_id."
                ),
            )
        publication_id = matched.id
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Could not detect publication name from PDF. Please pass publication_id.",
        )

    invoice = PurchaseInvoice(
        publication_id=publication_id,
        document_id=document.id,
        invoice_number=extracted["invoice_number"],
        invoice_date=extracted["invoice_date"],
        extraction_status=extracted["extraction_status"],
        tax_amount=Decimal("0.00"),
        notes=f"Extracted publication: {extracted_pub_name}" if extracted_pub_name else None,
    )

    for item_data in extracted["items"]:
        invoice.items.append(PurchaseInvoiceItem(**item_data))

    _recalculate_totals(invoice)
    saved = repo.save(db, invoice)

    # Attach transient attribute for the API response
    saved.extracted_publication_name = extracted_pub_name
    return saved


def get_purchase_invoice(db: Session, invoice_id: uuid.UUID) -> PurchaseInvoice:
    invoice = repo.get_by_id(db, invoice_id)
    if not invoice:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Purchase invoice not found",
        )
    return invoice


def list_purchase_invoices(
    db: Session,
    *,
    publication_id: uuid.UUID | None = None,
    extraction_status: str | None = None,
    skip: int = 0,
    limit: int = 50,
) -> list[PurchaseInvoice]:
    return repo.list_all(
        db,
        publication_id=publication_id,
        extraction_status=extraction_status,
        skip=skip,
        limit=limit,
    )


def review_purchase_invoice(
    db: Session, invoice_id: uuid.UUID, payload: PurchaseInvoiceReviewUpdate
) -> PurchaseInvoice:
    invoice = get_purchase_invoice(db, invoice_id)

    if invoice.extraction_status == "confirmed":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Confirmed purchase invoices are immutable and cannot be edited",
        )

    if payload.invoice_number is not None:
        invoice.invoice_number = payload.invoice_number
    if payload.invoice_date is not None:
        invoice.invoice_date = payload.invoice_date
    if payload.tax_amount is not None:
        invoice.tax_amount = payload.tax_amount
    if payload.notes is not None:
        invoice.notes = payload.notes

    if payload.items is not None:
        invoice.items.clear()
        for item_in in payload.items:
            net_unit = (
                item_in.net_unit_price
                if item_in.net_unit_price is not None
                else (
                    item_in.mrp
                    * (Decimal("100") - item_in.discount_percent)
                    / Decimal("100")
                ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            )
            line_total = (
                item_in.line_total
                if item_in.line_total is not None
                else (net_unit * item_in.quantity).quantize(
                    Decimal("0.01"), rounding=ROUND_HALF_UP
                )
            )
            invoice.items.append(
                PurchaseInvoiceItem(
                    book_name=item_in.book_name,
                    isbn=item_in.isbn,
                    quantity=item_in.quantity,
                    mrp=item_in.mrp,
                    discount_percent=item_in.discount_percent,
                    net_unit_price=net_unit,
                    line_total=line_total,
                )
            )

    invoice.extraction_status = "confirmed" if payload.mark_confirmed else "reviewed"
    _recalculate_totals(invoice)
    return repo.save(db, invoice)
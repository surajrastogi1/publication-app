import uuid
from decimal import Decimal
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.core.config import settings
from app.models.distributor import Distributor
from app.models.invoice import PurchaseInvoice, SalesInvoice
from app.models.publication import Publication


def _fmt_money(value: Decimal) -> str:
    return f"Rs. {value:,.2f}"


def generate_sales_invoice_pdf(
    sales_invoice: SalesInvoice,
    *,
    distributor: Distributor,
    purchase_invoice: PurchaseInvoice | None = None,
    publication: Publication | None = None,
) -> tuple[str, int, str]:
    """Generate a distributor invoice PDF and return (storage_path, size_bytes, file_name)."""
    target_dir = Path(settings.UPLOAD_DIR) / "sales_pdf"
    target_dir.mkdir(parents=True, exist_ok=True)

    safe_inv_no = "".join(
        c if c.isalnum() or c in ("-", "_") else "_"
        for c in sales_invoice.invoice_number
    )
    display_name = f"sales_invoice_{safe_inv_no}.pdf"
    stored_name = f"{uuid.uuid4().hex}.pdf"
    output_path = target_dir / stored_name

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        leftMargin=15 * mm,
        rightMargin=15 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "InvoiceTitle",
        parent=styles["Heading1"],
        fontSize=16,
        textColor=colors.HexColor("#1e293b"),
        spaceAfter=4,
    )
    normal_style = styles["Normal"]
    small_style = ParagraphStyle(
        "SmallMuted",
        parent=styles["Normal"],
        fontSize=8.5,
        textColor=colors.HexColor("#475569"),
    )

    elements = []

    # Header
    elements.append(Paragraph(f"<b>{settings.APP_NAME}</b> — Tax / Sales Invoice", title_style))
    elements.append(
        Paragraph(
            f"Invoice No: <b>{sales_invoice.invoice_number}</b> &nbsp;&nbsp;|&nbsp;&nbsp; "
            f"Date: <b>{sales_invoice.invoice_date.isoformat()}</b>",
            normal_style,
        )
    )
    if purchase_invoice:
        pub_name = publication.name if publication else "N/A"
        elements.append(
            Paragraph(
                f"Ref Purchase Invoice: {purchase_invoice.invoice_number} &nbsp;&nbsp;|&nbsp;&nbsp; "
                f"Publication: {pub_name}",
                small_style,
            )
        )
    elements.append(Spacer(1, 6 * mm))

    # Distributor details box
    dist_lines = [f"<b>Bill To:</b> {distributor.name}"]
    if distributor.business_name:
        dist_lines.append(distributor.business_name)
    if distributor.address:
        dist_lines.append(distributor.address)
    city_state = ", ".join(filter(None, [distributor.city, distributor.state]))
    if city_state:
        dist_lines.append(city_state)
    if distributor.phone:
        dist_lines.append(f"Phone: {distributor.phone}")
    if distributor.gstin:
        dist_lines.append(f"GSTIN: {distributor.gstin}")

    dist_table = Table([[Paragraph("<br/>".join(dist_lines), normal_style)]], colWidths=[180 * mm])
    dist_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
                ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    elements.append(dist_table)
    elements.append(Spacer(1, 6 * mm))

    # Line items table
    table_data = [["#", "Book Name", "Qty", "MRP", "Disc %", "Net Price", "Amount"]]
    for idx, item in enumerate(sales_invoice.items, start=1):
        table_data.append(
            [
                str(idx),
                Paragraph(item.book_name, normal_style),
                str(item.quantity),
                f"{item.mrp:,.2f}",
                f"{item.discount_percent:.2f}%",
                f"{item.net_unit_price:,.2f}",
                f"{item.line_total:,.2f}",
            ]
        )

    items_table = Table(
        table_data,
        colWidths=[10 * mm, 76 * mm, 14 * mm, 20 * mm, 18 * mm, 20 * mm, 22 * mm],
        repeatRows=1,
    )
    items_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 9),
                ("ALIGN", (0, 0), (0, -1), "CENTER"),
                ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(items_table)
    elements.append(Spacer(1, 5 * mm))

    # Totals summary
    totals_data = [
        ["Subtotal", _fmt_money(sales_invoice.subtotal)],
        ["Tax", _fmt_money(sales_invoice.tax_amount)],
        ["Grand Total", _fmt_money(sales_invoice.total_amount)],
    ]
    totals_table = Table(totals_data, colWidths=[140 * mm, 40 * mm])
    totals_table.setStyle(
        TableStyle(
            [
                ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
                ("FONTNAME", (0, 2), (-1, 2), "Helvetica-Bold"),
                ("FONTSIZE", (0, 2), (-1, 2), 11),
                ("LINEABOVE", (0, 2), (-1, 2), 1, colors.HexColor("#1e293b")),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    elements.append(totals_table)

    if sales_invoice.notes:
        elements.append(Spacer(1, 6 * mm))
        elements.append(Paragraph(f"<b>Notes:</b> {sales_invoice.notes}", small_style))

    doc.build(elements)

    return output_path.as_posix(), output_path.stat().st_size, display_name
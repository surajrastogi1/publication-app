import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from typing import Any

import fitz  # PyMuPDF
import pdfplumber


MONEY_RE = re.compile(r"[^\d.]")
INVOICE_NO_RE = re.compile(
    r"(?:invoice|bill|inv)\s*(?:no\.?|number|#)?\s*[:\-]?\s*([A-Z0-9\-\/]+)",
    re.IGNORECASE,
)
DATE_RE = re.compile(
    r"\b(\d{1,2}[\/\-]\d{1,2}[\/\-]\d{2,4}|\d{4}[\/\-]\d{1,2}[\/\-]\d{1,2})\b"
)
PUB_KEYWORDS_RE = re.compile(
    r"\b(publication|publications|publisher|publishers|prakashan|press|books?|house|distributors?)\b",
    re.IGNORECASE,
)
SKIP_HEADER_RE = re.compile(
    r"\b(tax\s*invoice|invoice|bill|cash\s*memo|gstin|date|original|duplicate|page|mobile|phone|tel|email|www\.)\b",
    re.IGNORECASE,
)

def _to_decimal(val: Any, default: str = "0.00") -> Decimal:
    if val is None:
        return Decimal(default)
    cleaned = MONEY_RE.sub("", str(val).strip())
    if not cleaned:
        return Decimal(default)
    try:
        return Decimal(cleaned).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except InvalidOperation:
        return Decimal(default)


def _to_int(val: Any, default: int = 1) -> int:
    if val is None:
        return default
    cleaned = re.sub(r"[^\d]", "", str(val).strip())
    return int(cleaned) if cleaned else default


def _parse_date(text: str) -> date | None:
    match = DATE_RE.search(text)
    if not match:
        return None
    raw = match.group(1).replace("-", "/")
    for fmt in ("%d/%m/%Y", "%d/%m/%y", "%Y/%m/%d"):
        try:
            return datetime.strptime(raw, fmt).date()
        except ValueError:
            continue
    return None


def _extract_raw_text(pdf_path: Path) -> str:
    chunks: list[str] = []
    with fitz.open(pdf_path) as doc:
        for page in doc:
            chunks.append(page.get_text("text"))
    return "\n".join(chunks)


def _match_header_indices(header_row: list[str]) -> dict[str, int]:
    """Map normalized column names to their index in a table header."""
    indices: dict[str, int] = {}
    for idx, cell in enumerate(header_row):
        h = (cell or "").lower().strip()
        if any(k in h for k in ("book", "title", "item", "description", "particular")):
            indices.setdefault("book_name", idx)
        elif "isbn" in h:
            indices.setdefault("isbn", idx)
        elif any(k in h for k in ("qty", "quantity", "pcs")):
            indices.setdefault("quantity", idx)
        elif any(k in h for k in ("mrp", "rate", "price")) and "net" not in h:
            indices.setdefault("mrp", idx)
        elif any(k in h for k in ("disc", "%")):
            indices.setdefault("discount_percent", idx)
        elif "net" in h:
            indices.setdefault("net_unit_price", idx)
        elif any(k in h for k in ("amount", "total")):
            indices.setdefault("line_total", idx)
    return indices


def _parse_table_rows(pdf_path: Path) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            for table in page.extract_tables() or []:
                if not table or len(table) < 2:
                    continue
                header_map = _match_header_indices(
                    [str(c or "") for c in table[0]]
                )
                if "book_name" not in header_map:
                    continue

                for row in table[1:]:
                    if not row:
                        continue
                    book_name = str(row[header_map["book_name"]] or "").strip()
                    # Skip empty rows or summary/total rows
                    if not book_name or book_name.lower().startswith(("total", "grand", "sub")):
                        continue

                    qty = _to_int(
                        row[header_map["quantity"]] if "quantity" in header_map else 1
                    )
                    mrp = _to_decimal(
                        row[header_map["mrp"]] if "mrp" in header_map else "0.00"
                    )
                    disc = _to_decimal(
                        row[header_map["discount_percent"]]
                        if "discount_percent" in header_map
                        else "0.00"
                    )
                    net_unit = (
                        _to_decimal(row[header_map["net_unit_price"]])
                        if "net_unit_price" in header_map
                        else (mrp * (Decimal("100") - disc) / Decimal("100")).quantize(
                            Decimal("0.01"), rounding=ROUND_HALF_UP
                        )
                    )
                    line_total = (
                        _to_decimal(row[header_map["line_total"]])
                        if "line_total" in header_map
                        else (net_unit * qty).quantize(
                            Decimal("0.01"), rounding=ROUND_HALF_UP
                        )
                    )

                    items.append(
                        {
                            "book_name": book_name[:255],
                            "isbn": (
                                str(row[header_map["isbn"]]).strip()[:32]
                                if "isbn" in header_map and row[header_map["isbn"]]
                                else None
                            ),
                            "quantity": max(qty, 1),
                            "mrp": mrp,
                            "discount_percent": disc,
                            "net_unit_price": net_unit,
                            "line_total": line_total,
                        }
                    )
    return items


def extract_invoice_from_pdf(pdf_path: Path) -> dict[str, Any]:
    raw_text = _extract_raw_text(pdf_path)

    publication_name = _extract_publication_name(raw_text)
    inv_match = INVOICE_NO_RE.search(raw_text)
    invoice_number = inv_match.group(1).strip()[:100] if inv_match else f"DRAFT-{pdf_path.stem[:8].upper()}"
    invoice_date = _parse_date(raw_text)

    items = _parse_table_rows(pdf_path)

    return {
        "publication_name": publication_name,
        "invoice_number": invoice_number,
        "invoice_date": invoice_date,
        "items": items,
        "extraction_status": "extracted" if items else "failed",
    }

def _extract_publication_name(raw_text: str) -> str | None:
    """Extract likely publication name from the top lines of the invoice."""
    top_lines = [
        line.strip()
        for line in raw_text.splitlines()[:12]
        if line.strip() and len(line.strip()) >= 3
    ]

    # 1. Best match: line containing publication/publisher keywords
    for line in top_lines:
        if PUB_KEYWORDS_RE.search(line) and not SKIP_HEADER_RE.search(line):
            return line[:200]

    # 2. Fallback: first clean header line (usually the letterhead name)
    for line in top_lines:
        if not SKIP_HEADER_RE.search(line) and not re.match(r"^[\d\W]+$", line):
            return line[:200]

    return None
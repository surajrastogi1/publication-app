from decimal import Decimal, ROUND_HALF_UP
from app.models.invoice import PurchaseInvoice
from app.schemas.sales_invoice import (
    CalculatedItemPreview,
    DiscountCalculationResponse,
    ItemDiscountOverride,
)


def _money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def calculate_distributor_pricing(
    purchase_invoice: PurchaseInvoice,
    *,
    applied_discount_percent: Decimal,
    tax_amount: Decimal = Decimal("0.00"),
    item_overrides: list[ItemDiscountOverride] | None = None,
) -> DiscountCalculationResponse:
    """Calculate distributor prices and gross margin from a PurchaseInvoice."""
    override_map = {
        o.purchase_invoice_item_id: o.discount_percent
        for o in (item_overrides or [])
    }

    calculated_items: list[CalculatedItemPreview] = []
    subtotal = Decimal("0.00")
    purchase_items_total = Decimal("0.00")

    for item in purchase_invoice.items:
        disc = override_map.get(item.id, applied_discount_percent)
        net_unit_price = _money(
            item.mrp * (Decimal("100") - disc) / Decimal("100")
        )
        line_total = _money(net_unit_price * item.quantity)
        line_margin = _money(line_total - item.line_total)

        subtotal += line_total
        purchase_items_total += item.line_total

        calculated_items.append(
            CalculatedItemPreview(
                purchase_invoice_item_id=item.id,
                book_name=item.book_name,
                isbn=item.isbn,
                quantity=item.quantity,
                mrp=item.mrp,
                original_discount_percent=item.discount_percent,
                original_line_total=item.line_total,
                distributor_discount_percent=disc,
                net_unit_price=net_unit_price,
                line_total=line_total,
                line_margin=line_margin,
            )
        )

    total_amount = _money(subtotal + tax_amount)
    gross_margin = _money(subtotal - purchase_items_total)

    return DiscountCalculationResponse(
        purchase_invoice_id=purchase_invoice.id,
        applied_discount_percent=applied_discount_percent,
        purchase_total=_money(purchase_items_total),
        subtotal=_money(subtotal),
        tax_amount=_money(tax_amount),
        total_amount=total_amount,
        gross_margin=gross_margin,
        items=calculated_items,
    )
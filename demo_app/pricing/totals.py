from demo_app.pricing.discounts import apply_discounts
from demo_app.pricing.taxes import calculate_taxes


def calculate_order_total(items, cart, customer):
    subtotal = 0
    item_rows = []

    for item in items:
        row = calculate_item_total(item, customer)
        item_rows.append(row)
        subtotal += row["line_total"]

    discounts = apply_discounts(subtotal, cart, customer, items)
    taxable_amount = max(subtotal - discounts["amount"], 0)
    taxes = calculate_taxes(taxable_amount, customer, cart)
    grand_total = round(taxable_amount + taxes["amount"], 2)

    return {
        "subtotal": round(subtotal, 2),
        "discounts": discounts,
        "taxes": taxes,
        "grand_total": grand_total,
        "items": item_rows,
    }


def calculate_item_total(item, customer):
    unit_price = item["price"]
    qty = item.get("qty", 1)

    if item["type"] == "promo":
        line_total = 0
    elif item["type"] == "service" and customer["priority"] == "fast_lane":
        line_total = unit_price * qty * 0.5
    else:
        line_total = unit_price * qty

    if item["source"].startswith("bundle"):
        line_total = line_total * 0.85

    return {
        "sku": item["sku"],
        "type": item["type"],
        "qty": qty,
        "line_total": round(line_total, 2),
    }


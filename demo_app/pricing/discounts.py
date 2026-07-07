def apply_discounts(subtotal, cart, customer, items):
    coupon = cart.get("coupon")
    discount = 0
    reasons = []

    if customer["segment"] == "vip":
        discount += subtotal * 0.10
        reasons.append("vip")

    if coupon == "FLASH20" and cart.get("channel") == "mobile":
        discount += subtotal * 0.20
        reasons.append("mobile_flash")
    elif coupon == "WELCOME10" and customer["segment"] == "new_lead":
        discount += subtotal * 0.10
        reasons.append("welcome")
    elif coupon:
        reasons.append("coupon_not_applicable")

    for item in items:
        if item["type"] == "digital" and item["qty"] >= 2:
            discount += item["price"] * 0.05
            reasons.append(f"digital_bulk:{item['sku']}")

    return {
        "amount": round(discount, 2),
        "reasons": reasons,
    }


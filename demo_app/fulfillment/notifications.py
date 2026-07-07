def build_notifications(customer, items, pricing, payment, fulfillment):
    messages = []

    if payment["status"] == "approved":
        messages.append(build_message("order_confirmed", customer, pricing))
    elif payment["status"] == "review":
        messages.append(build_message("manual_review", customer, pricing))
    else:
        messages.append(build_message("payment_failed", customer, pricing))

    if fulfillment["digital"]["count"] > 0:
        messages.append({
            "type": "digital_delivery",
            "target": customer["id"],
            "payload": {"licenses": fulfillment["digital"]["count"]},
        })

    for blocked in fulfillment["blocked_items"]:
        messages.append({
            "type": "stock_issue",
            "target": customer["id"],
            "payload": {"sku": blocked["item"]["sku"], "reason": blocked["reason"]},
        })

    if any(item["type"] == "promo" for item in items):
        messages.append({
            "type": "promo_summary",
            "target": customer["id"],
            "payload": {"items": len(items)},
        })

    return messages


def build_message(kind, customer, pricing):
    if kind == "order_confirmed":
        subject = "Order confirmed"
    elif kind == "manual_review":
        subject = "Order under review"
    else:
        subject = "Payment failed"

    return {
        "type": kind,
        "target": customer["id"],
        "payload": {
            "subject": subject,
            "total": pricing["grand_total"],
            "priority": customer["priority"],
        },
    }


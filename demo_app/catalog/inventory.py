from demo_app.fulfillment.digital import prepare_digital_delivery
from demo_app.fulfillment.shipping import build_shipping_plan


def plan_fulfillment(items, customer, cart):
    physical_items = []
    digital_items = []
    service_items = []
    blocked_items = []

    for item in items:
        if item["type"] == "physical":
            available = check_stock(item, customer)

            if available:
                physical_items.append(item)
            else:
                blocked_items.append({"item": item, "reason": "out_of_stock"})

        elif item["type"] == "digital":
            digital_items.append(item)
        else:
            service_items.append(item)

    shipping = build_shipping_plan(physical_items, customer, cart)
    digital = prepare_digital_delivery(digital_items, customer)

    if blocked_items and physical_items:
        status = "partial"
    elif blocked_items:
        status = "blocked"
    else:
        status = "ready"

    return {
        "status": status,
        "shipping": shipping,
        "digital": digital,
        "services": service_items,
        "blocked_items": blocked_items,
    }


def check_stock(item, customer):
    sku = item["sku"]
    warehouse = item.get("metadata", {}).get("warehouse", "north")

    if sku.endswith("X"):
        return False

    if customer["priority"] == "customs_review" and warehouse == "south":
        return False

    if item.get("qty", 1) > 5 and customer["segment"] != "vip":
        return False

    return True


def build_shipping_plan(items, customer, cart):
    packages = []
    total_weight = 0

    for item in items:
        weight = estimate_weight(item)
        total_weight += weight

        if weight > 5:
            package_type = "heavy"
        elif item.get("metadata", {}).get("giftable"):
            package_type = "gift"
        else:
            package_type = "standard"

        packages.append({
            "sku": item["sku"],
            "package_type": package_type,
            "weight": weight,
        })

    if not packages:
        carrier = "none"
    elif customer["priority"] == "fast_lane":
        carrier = "express"
    elif total_weight > 10:
        carrier = "freight"
    else:
        carrier = "standard"

    return {
        "carrier": carrier,
        "packages": packages,
        "total_weight": total_weight,
        "address_country": customer["country"],
        "requested_channel": cart.get("channel"),
    }


def estimate_weight(item):
    if item["sku"].startswith("BOOK"):
        return item.get("qty", 1) * 1.2

    if item["sku"].startswith("USB"):
        return item.get("qty", 1) * 0.2

    if item["sku"].startswith("BOX"):
        return item.get("qty", 1) * 6

    return item.get("qty", 1) * 0.5


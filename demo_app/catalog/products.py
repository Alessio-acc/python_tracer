from demo_app.catalog.bundles import expand_bundle


def expand_cart(cart, customer):
    expanded = []

    for item in cart.get("items", []):
        if item.get("qty", 0) <= 0:
            continue

        if item["type"] == "bundle":
            bundle_items = expand_bundle(item)
            expanded.extend(bundle_items)
            continue

        normalized = normalize_product(item, cart, customer)

        if normalized["type"] == "promo" and customer["segment"] not in ["vip", "loyal"]:
            normalized["metadata"]["skip_reason"] = "promo_requires_loyal_customer"
            normalized["price"] = 0

        expanded.append(normalized)

    return expanded


def normalize_product(item, cart, customer):
    metadata = {
        "channel": cart.get("channel", "web"),
        "tags": list(item.get("tags", [])),
        "customer_segment": customer["segment"],
    }

    if item["type"] == "digital":
        metadata["requires_license"] = True
    elif item["type"] == "physical":
        metadata["warehouse"] = item.get("warehouse", "north")
    elif item["type"] == "service":
        metadata["requires_operator"] = True

    if cart.get("channel") == "mobile":
        metadata["tags"].append("mobile_flow")

    return {
        "sku": item["sku"],
        "type": item["type"],
        "qty": item.get("qty", 1),
        "price": item.get("price", 0),
        "source": "cart",
        "metadata": metadata,
    }


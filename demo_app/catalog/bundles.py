def expand_bundle(item):
    components = item.get("components", [])
    expanded = []

    for index, sku in enumerate(components, start=1):
        if sku.startswith("COURSE"):
            product_type = "digital"
            base_price = 75
        elif sku.startswith("USB"):
            product_type = "physical"
            base_price = 18
        else:
            product_type = "physical"
            base_price = 30

        expanded.append({
            "sku": sku,
            "type": product_type,
            "qty": item.get("qty", 1),
            "price": base_price,
            "source": f"bundle:{item['sku']}",
            "bundle_position": index,
            "metadata": {
                "giftable": product_type == "physical",
                "tags": ["bundle_component", product_type],
            },
        })

    if not expanded:
        expanded.append({
            "sku": f"{item['sku']}-EMPTY",
            "type": "service",
            "qty": 1,
            "price": 0,
            "source": "empty_bundle",
            "metadata": {"tags": ["manual_check"]},
        })

    return expanded


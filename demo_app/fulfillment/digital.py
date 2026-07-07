def prepare_digital_delivery(items, customer):
    licenses = []
    warnings = []

    for item in items:
        if customer["risk"]["level"] == "high":
            warnings.append({"sku": item["sku"], "reason": "license_after_review"})
            continue

        licenses.append({
            "sku": item["sku"],
            "license": f"LIC-{customer['id']}-{item['sku']}",
            "email_required": "marketing" not in customer["flags"],
        })

    return {
        "count": len(licenses),
        "licenses": licenses,
        "warnings": warnings,
    }


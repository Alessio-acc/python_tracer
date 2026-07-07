from demo_app.customers.risk import calculate_risk
from demo_app.customers.segmentation import assign_segment


def build_customer_context(raw_customer):
    history = raw_customer.get("history", {})
    flags = normalize_flags(raw_customer.get("flags", []), history)
    segment = assign_segment(raw_customer, flags)
    risk = calculate_risk(raw_customer, flags, segment)

    context = {
        "id": raw_customer["id"],
        "tier": raw_customer.get("tier", "standard"),
        "country": raw_customer.get("country", "IT"),
        "flags": flags,
        "history": history,
        "segment": segment,
        "risk": risk,
    }

    if "vip" in flags and risk["level"] != "high":
        context["priority"] = "fast_lane"
    elif raw_customer.get("country") not in ["IT", "FR", "DE", "ES"]:
        context["priority"] = "customs_review"
    else:
        context["priority"] = "normal"

    return context


def normalize_flags(flags, history):
    normalized = []

    for flag in flags:
        if not flag:
            continue

        cleaned = flag.strip().lower()

        if cleaned == "newsletter":
            normalized.append("marketing")
        elif cleaned == "fast_checkout":
            normalized.append("trusted_device")
        else:
            normalized.append(cleaned)

    if history.get("orders", 0) >= 10:
        normalized.append("repeat_buyer")

    if history.get("returns", 0) > 3:
        normalized.append("return_heavy")

    return sorted(set(normalized))


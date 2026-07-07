def assign_segment(customer, flags):
    tier = customer.get("tier", "standard")
    history = customer.get("history", {})
    orders = history.get("orders", 0)
    total_spend = history.get("total_spend", 0)

    if tier == "gold" and total_spend > 1000:
        return "vip"

    if tier in ["gold", "silver"] and orders >= 5:
        return "loyal"

    if "marketing" in flags and orders == 0:
        return "new_lead"

    if history.get("returns", 0) > orders / 2 and orders > 2:
        return "unstable"

    return "standard"


def evaluate_payment_risk(customer, pricing, payment, fulfillment):
    signals = []
    score = customer["risk"]["score"]

    if pricing["grand_total"] > 500:
        score += 20
        signals.append("large_amount")

    if payment.get("attempt", 1) > 1:
        score += 15
        signals.append("retry")

    if fulfillment["status"] == "partial":
        score += 10
        signals.append("partial_fulfillment")

    if payment.get("method") == "wire_transfer":
        score -= 5
        signals.append("wire_transfer")

    if score >= 90:
        decision = "reject"
    elif score >= 60:
        decision = "review"
    else:
        decision = "allow"

    return {
        "score": score,
        "decision": decision,
        "signals": signals,
    }


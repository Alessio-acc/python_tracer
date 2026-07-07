def calculate_risk(customer, flags, segment):
    score = customer.get("risk_score", 0)
    history = customer.get("history", {})
    reasons = []

    if history.get("late_payments", 0) > 0:
        score += history["late_payments"] * 15
        reasons.append("late_payments")

    if "return_heavy" in flags:
        score += 20
        reasons.append("many_returns")

    if customer.get("country") not in ["IT", "FR", "DE", "ES"]:
        score += 25
        reasons.append("country_review")

    if segment == "vip":
        score -= 10
        reasons.append("vip_discount")

    if score >= 75:
        level = "high"
    elif score >= 40:
        level = "medium"
    else:
        level = "low"

    return {
        "score": max(score, 0),
        "level": level,
        "reasons": reasons,
    }


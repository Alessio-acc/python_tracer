from demo_app.payment.fraud import evaluate_payment_risk


def authorize_payment(customer, pricing, payment, fulfillment):
    fraud = evaluate_payment_risk(customer, pricing, payment, fulfillment)

    if fraud["decision"] == "reject":
        return {
            "status": "rejected",
            "reason": "fraud_reject",
            "fraud": fraud,
        }

    if fraud["decision"] == "review":
        return {
            "status": "review",
            "reason": "fraud_review",
            "fraud": fraud,
        }

    gateway_response = call_fake_gateway(payment, pricing)

    if gateway_response["code"] == "OK":
        status = "approved"
    elif gateway_response["code"] == "SOFT_DECLINE":
        status = "review"
    else:
        status = "rejected"

    return {
        "status": status,
        "reason": gateway_response["code"],
        "fraud": fraud,
        "gateway": gateway_response,
    }


def call_fake_gateway(payment, pricing):
    method = payment.get("method", "card")
    amount = pricing["grand_total"]

    if method == "card" and amount < 300:
        return {"code": "OK", "auth_id": "AUTH-100"}

    if method == "card" and payment.get("attempt", 1) == 1:
        return {"code": "SOFT_DECLINE", "auth_id": None}

    if method == "wallet":
        return {"code": "OK", "auth_id": "WALLET-9"}

    return {"code": "HARD_DECLINE", "auth_id": None}


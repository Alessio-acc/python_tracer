def calculate_taxes(amount, customer, cart):
    country = customer.get("country", "IT")

    if country == "IT":
        rate = 0.22
    elif country in ["FR", "DE", "ES"]:
        rate = 0.20
    else:
        rate = 0.0

    if cart.get("tax_exempt"):
        rate = 0.0

    return {
        "country": country,
        "rate": rate,
        "amount": round(amount * rate, 2),
    }


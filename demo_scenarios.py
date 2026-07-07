SCENARIOS = {
    "happy_path_gold_mobile": {
        "customer": {
            "id": "C-100",
            "tier": "gold",
            "country": "IT",
            "risk_score": 18,
            "flags": ["newsletter", "fast_checkout", "VIP"],
            "history": {
                "orders": 18,
                "returns": 1,
                "late_payments": 0,
                "total_spend": 1420,
            },
        },
        "cart": {
            "channel": "mobile",
            "coupon": "FLASH20",
            "items": [
                {"sku": "BOOK-1", "type": "physical", "price": 30, "qty": 2},
                {"sku": "COURSE-7", "type": "digital", "price": 80, "qty": 1},
                {
                    "sku": "BUNDLE-9",
                    "type": "bundle",
                    "qty": 1,
                    "components": ["BOOK-2", "USB-1", "COURSE-8"],
                },
                {"sku": "PROMO-1", "type": "promo", "price": 0, "qty": 1},
            ],
        },
        "payment": {
            "method": "wallet",
            "country": "IT",
            "attempt": 1,
        },
    },
    "risky_customer_review": {
        "customer": {
            "id": "C-404",
            "tier": "standard",
            "country": "BR",
            "risk_score": 48,
            "flags": ["newsletter"],
            "history": {
                "orders": 7,
                "returns": 5,
                "late_payments": 2,
                "total_spend": 260,
            },
        },
        "cart": {
            "channel": "web",
            "coupon": "FLASH20",
            "items": [
                {"sku": "BOX-X", "type": "physical", "price": 250, "qty": 1, "warehouse": "south"},
                {"sku": "COURSE-1", "type": "digital", "price": 120, "qty": 2},
                {"sku": "SERVICE-9", "type": "service", "price": 90, "qty": 1},
            ],
        },
        "payment": {
            "method": "card",
            "country": "BR",
            "attempt": 2,
        },
    },
    "mixed_cart_partial_fulfillment": {
        "customer": {
            "id": "C-212",
            "tier": "silver",
            "country": "DE",
            "risk_score": 22,
            "flags": ["fast_checkout"],
            "history": {
                "orders": 6,
                "returns": 0,
                "late_payments": 0,
                "total_spend": 740,
            },
        },
        "cart": {
            "channel": "partner",
            "coupon": "WELCOME10",
            "items": [
                {"sku": "BOOK-9", "type": "physical", "price": 42, "qty": 2},
                {"sku": "USB-X", "type": "physical", "price": 18, "qty": 1},
                {
                    "sku": "BUNDLE-EMPTY",
                    "type": "bundle",
                    "qty": 1,
                    "components": [],
                },
                {"sku": "COURSE-3", "type": "digital", "price": 65, "qty": 1},
            ],
        },
        "payment": {
            "method": "card",
            "country": "DE",
            "attempt": 1,
        },
    },
}

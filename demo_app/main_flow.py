from demo_app.catalog.inventory import plan_fulfillment
from demo_app.catalog.products import expand_cart
from demo_app.customers.profile import build_customer_context
from demo_app.fulfillment.notifications import build_notifications
from demo_app.payment.gateway import authorize_payment
from demo_app.pricing.totals import calculate_order_total


def process_checkout(request):
    customer = build_customer_context(request["customer"])
    items = expand_cart(request["cart"], customer)
    pricing = calculate_order_total(items, request["cart"], customer)
    fulfillment = plan_fulfillment(items, customer, request["cart"])
    payment = authorize_payment(customer, pricing, request["payment"], fulfillment)
    notifications = build_notifications(customer, items, pricing, payment, fulfillment)

    if payment["status"] == "approved" and fulfillment["status"] == "ready":
        status = "confirmed"
    elif payment["status"] == "review" or fulfillment["status"] == "partial":
        status = "manual_review"
    else:
        status = "rejected"

    return {
        "status": status,
        "customer_id": customer["id"],
        "segment": customer["segment"],
        "risk": customer["risk"]["level"],
        "total": pricing["grand_total"],
        "payment": payment,
        "fulfillment": fulfillment,
        "notifications": notifications,
    }

"""Pure calculation functions for Order Tracker statistics and charts."""

from db import ALLOWED_STATUSES


def compute_order_stats(orders: list[dict]) -> dict:
    """Compute summary statistics and status breakdowns for a list of orders."""
    total_orders = len(orders)
    total_value = round(sum(float(o["total_price"]) for o in orders), 2) if total_orders > 0 else 0.0
    average_value = round(total_value / total_orders, 2) if total_orders > 0 else None

    status_counts = {status: 0 for status in ALLOWED_STATUSES}
    status_totals = {status: 0.0 for status in ALLOWED_STATUSES}

    for order in orders:
        status = order.get("status")
        if status in status_counts:
            status_counts[status] += 1
            status_totals[status] = round(status_totals[status] + float(order["total_price"]), 2)

    return {
        "total_orders": total_orders,
        "total_value": total_value,
        "average_value": average_value,
        "status_counts": status_counts,
        "status_totals": status_totals,
    }

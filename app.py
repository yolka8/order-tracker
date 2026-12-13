import pandas as pd
import streamlit as st

from calculations import compute_order_stats
from db import DEFAULT_DB_PATH, get_customers, get_orders, get_suppliers, init_db

st.set_page_config(page_title="Order Tracker", page_icon="📦", layout="wide")
db_path = DEFAULT_DB_PATH
init_db(db_path)

st.sidebar.title("📦 Order Tracker")
page = st.sidebar.radio("Navigation", ["Dashboard"])


def format_orders_df(orders_list: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(orders_list)
    cols = [
        "order_id", "item_name", "quantity", "unit_price", "total_price",
        "customer_name", "supplier_name", "carrier_name",
        "order_date", "expected_delivery_date", "status",
    ]
    return df[[c for c in cols if c in df.columns]]


if page == "Dashboard":
    st.title("Order Tracker Dashboard")
    st.info("Summary metrics below reflect **all active (non-deleted) orders** in the database.")

    all_orders = get_orders(include_deleted=False, db_path=db_path)
    customers = get_customers(db_path=db_path)
    suppliers = get_suppliers(db_path=db_path)
    stats = compute_order_stats(all_orders)

    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("Total Orders", stats["total_orders"])
    c2.metric("Pending", stats["status_counts"]["Pending"])
    c3.metric("Processing", stats["status_counts"]["Processing"])
    c4.metric("Delivered", stats["status_counts"]["Delivered"])
    c5.metric("Customers", len(customers))
    c6.metric("Suppliers", len(suppliers))

    m1, m2 = st.columns(2)
    m1.metric("Total Order Value (USD)", f"${stats['total_value']:,.2f}")
    avg_display = f"${stats['average_value']:,.2f}" if stats["average_value"] is not None else "N/A"
    m2.metric("Average Order Value (USD)", avg_display)

    st.subheader("Orders by Status (Count)")
    chart_df = pd.DataFrame(
        {"Status": list(stats["status_counts"].keys()), "Order Count": list(stats["status_counts"].values())}
    ).set_index("Status")
    st.bar_chart(chart_df)

    st.subheader("Recent Orders")
    if all_orders:
        st.dataframe(format_orders_df(all_orders[:8]), use_container_width=True, hide_index=True)
    else:
        st.info("No active orders in the database yet.")

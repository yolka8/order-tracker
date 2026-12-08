import streamlit as st
from db import init_db, get_orders, get_customers

st.set_page_config(page_title="Order Tracker (Week 13)", layout="wide")

init_db()

st.title("Order Tracker — Week 13 Prototype")
st.caption("Initial database schema, linked tables, and basic read-back check.")

customers = get_customers()
orders = get_orders()

col1, col2 = st.columns(2)
col1.metric("Customers", len(customers))
col2.metric("Active Orders", len(orders))

st.subheader("Orders")
if orders:
    st.dataframe(orders, use_container_width=True)
else:
    st.info("No orders yet. Run `python seed_data.py` to load sample data.")

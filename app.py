from datetime import date
import pandas as pd
import streamlit as st

from calculations import compute_order_stats
from db import (
    ALLOWED_STATUSES,
    DEFAULT_DB_PATH,
    add_carrier,
    add_customer,
    add_order,
    add_supplier,
    bulk_update_order_status,
    get_carriers,
    get_customers,
    get_order_history,
    get_orders,
    get_setting,
    get_suppliers,
    init_db,
    restore_order,
    set_setting,
    soft_delete_order,
    update_order,
)

st.set_page_config(page_title="Order Tracker", page_icon="📦", layout="wide")

if "db_path" not in st.session_state:
    st.session_state.db_path = DEFAULT_DB_PATH

db_path = st.session_state.db_path
init_db(db_path)

saved_theme = get_setting("theme_mode", "Ocean Light", db_path=db_path)
if "theme_mode" not in st.session_state:
    st.session_state.theme_mode = saved_theme

if st.session_state.theme_mode == "Ocean Light":
    st.markdown(
        """
        <style>
        .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {
            background-color: #f0f7ff !important;
            color: #0f172a !important;
        }
        section[data-testid="stSidebar"] {
            background-color: #dbeafe !important;
            color: #0f172a !important;
        }
        .stApp h1, .stApp h2, .stApp h3, .stApp p, .stApp label,
        section[data-testid="stSidebar"] p, section[data-testid="stSidebar"] label,
        [data-testid="stMetricValue"], [data-testid="stMetricLabel"] {
            color: #0f172a !important;
        }
        .stButton > button, .stFormSubmitButton > button {
            background-color: #0284c7 !important;
            color: #ffffff !important;
            border: 1px solid #0369a1 !important;
            border-radius: 6px !important;
        }
        .stButton > button:hover, .stFormSubmitButton > button:hover {
            background-color: #0369a1 !important;
            color: #ffffff !important;
        }
        div[data-baseweb="input"] > div, div[data-baseweb="select"] > div, textarea {
            background-color: #ffffff !important;
            color: #0f172a !important;
            border: 1px solid #93c5fd !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
elif st.session_state.theme_mode == "Midnight Dark":
    st.markdown(
        """
        <style>
        .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {
            background-color: #0b1120 !important;
            color: #e2e8f0 !important;
        }
        section[data-testid="stSidebar"] {
            background-color: #132038 !important;
            color: #e2e8f0 !important;
        }
        .stApp h1, .stApp h2, .stApp h3, .stApp p, .stApp label,
        section[data-testid="stSidebar"] p, section[data-testid="stSidebar"] label,
        [data-testid="stMetricValue"], [data-testid="stMetricLabel"] {
            color: #e2e8f0 !important;
        }
        .stButton > button, .stFormSubmitButton > button {
            background-color: #0284c7 !important;
            color: #ffffff !important;
            border: 1px solid #38bdf8 !important;
            border-radius: 6px !important;
        }
        .stButton > button:hover, .stFormSubmitButton > button:hover {
            background-color: #0ea5e9 !important;
            color: #0f172a !important;
        }
        div[data-baseweb="input"] > div, div[data-baseweb="select"] > div, textarea {
            background-color: #1e293b !important;
            color: #f8fafc !important;
            border: 1px solid #334155 !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


@st.dialog("➕ New Order")
def quick_add_order_dialog() -> None:
    with st.expander("➕ Quick Add Customer, Supplier, or Carrier"):
        q1, q2, q3 = st.tabs(["Customer", "Supplier", "Carrier"])
        with q1:
            with st.form("modal_quick_cust", clear_on_submit=True):
                qc_name = st.text_input("Customer Name *")
                qc_email = st.text_input("Email")
                qc_phone = st.text_input("Phone")
                qc_addr = st.text_input("Address")
                if st.form_submit_button("Save Customer"):
                    try:
                        cid = add_customer(qc_name, qc_email, qc_phone, qc_addr, db_path=db_path)
                        st.success(f"Customer #{cid} added! Select them below.")
                    except ValueError as err:
                        st.error(str(err))
        with q2:
            with st.form("modal_quick_supp", clear_on_submit=True):
                qs_name = st.text_input("Supplier Name *")
                qs_contact = st.text_input("Contact Person")
                qs_email = st.text_input("Email")
                qs_phone = st.text_input("Phone")
                qs_addr = st.text_input("Address")
                if st.form_submit_button("Save Supplier"):
                    try:
                        sid = add_supplier(qs_name, qs_contact, qs_email, qs_phone, qs_addr, db_path=db_path)
                        st.success(f"Supplier #{sid} added! Select them below.")
                    except ValueError as err:
                        st.error(str(err))
        with q3:
            with st.form("modal_quick_carr", clear_on_submit=True):
                qcr_name = st.text_input("Carrier Name *")
                qcr_phone = st.text_input("Phone")
                qcr_url = st.text_input("Tracking URL")
                if st.form_submit_button("Save Carrier"):
                    try:
                        crid = add_carrier(qcr_name, qcr_phone, qcr_url, db_path=db_path)
                        st.success(f"Carrier #{crid} added! Select them below.")
                    except ValueError as err:
                        st.error(str(err))

    customers = get_customers(db_path=db_path)
    suppliers = get_suppliers(db_path=db_path)
    carriers = get_carriers(db_path=db_path)

    if not customers or not suppliers:
        st.warning("Please add at least one Customer and one Supplier above before creating an order.")
        return

    with st.form("quick_modal_order_form", clear_on_submit=True):
        item_name = st.text_input("Item Name *")
        c1, c2 = st.columns(2)
        quantity = c1.number_input("Quantity *", step=1, value=1)
        unit_price = c2.number_input("Unit Price (USD) *", step=1.0, value=10.0)

        cust_map = {f"{c['name']} (#{c['customer_id']})": c["customer_id"] for c in customers}
        supp_map = {f"{s['name']} (#{s['supplier_id']})": s["supplier_id"] for s in suppliers}
        carr_map = {"Unassigned": None}
        for cr in carriers:
            carr_map[f"{cr['name']} (#{cr['carrier_id']})"] = cr["carrier_id"]

        cust_choice = st.selectbox("Customer *", list(cust_map.keys()))
        supp_choice = st.selectbox("Supplier *", list(supp_map.keys()))
        carr_choice = st.selectbox("Carrier", list(carr_map.keys()))

        d1, d2 = st.columns(2)
        order_date_val = d1.date_input("Order Date *", value=date.today())
        expected_date_val = d2.date_input("Expected Delivery Date", value=date.today())
        status_val = st.selectbox("Status *", list(ALLOWED_STATUSES))

        if st.form_submit_button("Save Order"):
            try:
                new_id = add_order(
                    item_name=item_name,
                    quantity=int(quantity),
                    unit_price=float(unit_price),
                    order_date=order_date_val.isoformat(),
                    expected_delivery_date=expected_date_val.isoformat(),
                    status=status_val,
                    customer_id=cust_map[cust_choice],
                    supplier_id=supp_map[supp_choice],
                    carrier_id=carr_map[carr_choice],
                    db_path=db_path,
                )
                st.success(f"Order #{new_id} added!")
                st.rerun()
            except ValueError as err:
                st.error(str(err))


st.sidebar.title("📦 Order Tracker")
if st.sidebar.button("➕ New Order", use_container_width=True):
    quick_add_order_dialog()
page = st.sidebar.radio(
    "Navigation",
    ["Dashboard", "Orders", "Customers", "Suppliers", "Carriers", "Deleted Orders", "Settings"],
)
st.sidebar.caption(f"Database: `{db_path}`")


def format_orders_df(orders_list: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(orders_list)
    cols = [
        "order_id",
        "item_name",
        "quantity",
        "unit_price",
        "total_price",
        "customer_name",
        "supplier_name",
        "carrier_name",
        "order_date",
        "expected_delivery_date",
        "status",
    ]
    return df[[c for c in cols if c in df.columns]]


# ==================== DASHBOARD ====================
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

    m1, m2, m3 = st.columns(3)
    m1.metric("Total Order Value (USD)", f"${stats['total_value']:,.2f}")
    avg_display = f"${stats['average_value']:,.2f}" if stats["average_value"] is not None else "N/A"
    m2.metric("Average Order Value (USD)", avg_display)
    m3.metric("Cancelled", stats["status_counts"]["Cancelled"])

    st.subheader("Orders by Status (Count)")
    chart_df = pd.DataFrame(
        {
            "Status": list(stats["status_counts"].keys()),
            "Order Count": list(stats["status_counts"].values()),
        }
    ).set_index("Status")
    st.bar_chart(chart_df)

    st.subheader("Recent Orders")
    if all_orders:
        st.dataframe(format_orders_df(all_orders[:8]), use_container_width=True, hide_index=True)
    else:
        st.info("No active orders in the database yet.")


# ==================== ORDERS ====================
elif page == "Orders":
    st.title("Orders Management")

    customers = get_customers(db_path=db_path)
    suppliers = get_suppliers(db_path=db_path)
    carriers = get_carriers(db_path=db_path)

    st.subheader("Search & Filter Orders")
    f1, f2, f3 = st.columns([2, 1, 1])
    search_text = f1.text_input("Search by Item, Customer, or Supplier", placeholder="e.g. Keyboard")
    status_filter = f2.selectbox("Filter by Status", ["All"] + list(ALLOWED_STATUSES))

    customer_options = {"All Customers": None}
    for c in customers:
        customer_options[f"{c['name']} (#{c['customer_id']})"] = c["customer_id"]
    selected_cust_label = f3.selectbox("Filter by Customer", list(customer_options.keys()))
    selected_cust_id = customer_options[selected_cust_label]

    filtered_orders = get_orders(
        include_deleted=False,
        search_text=search_text,
        status_filter=status_filter,
        customer_id=selected_cust_id,
        db_path=db_path,
    )
    all_active_count = len(get_orders(include_deleted=False, db_path=db_path))
    filtered_stats = compute_order_stats(filtered_orders)

    st.caption(
        f"Statistics below reflect **filtered results** ({filtered_stats['total_orders']} of {all_active_count} active orders)."
    )
    s1, s2, s3 = st.columns(3)
    s1.metric("Filtered Order Count", filtered_stats["total_orders"])
    s2.metric("Filtered Total Value (USD)", f"${filtered_stats['total_value']:,.2f}")
    f_avg = f"${filtered_stats['average_value']:,.2f}" if filtered_stats["average_value"] is not None else "N/A"
    s3.metric("Filtered Average Value (USD)", f_avg)

    if filtered_orders:
        st.caption("Tip: Select one or more rows using the checkboxes on the left to update their status in bulk.")
        selection = st.dataframe(
            format_orders_df(filtered_orders),
            use_container_width=True,
            hide_index=True,
            on_select="rerun",
            selection_mode="multi-row",
        )
        if selection and selection.selection and selection.selection.rows:
            selected_ids = [filtered_orders[idx]["order_id"] for idx in selection.selection.rows]
            with st.container(border=True):
                st.write(f"**Bulk Status Update** — Selected orders: {', '.join(f'#{oid}' for oid in selected_ids)}")
                b1, b2, b3 = st.columns([1, 2, 1])
                bulk_status = b1.selectbox("New Status", list(ALLOWED_STATUSES), key="bulk_status_select")
                bulk_note = b2.text_input("Status Note (optional)", placeholder="e.g. Shipped in batch", key="bulk_note_input")
                if b3.button("Update Selected", use_container_width=True):
                    try:
                        cnt = bulk_update_order_status(selected_ids, bulk_status, bulk_note, db_path=db_path)
                        st.success(f"Updated status to '{bulk_status}' for {cnt} order(s).")
                        st.rerun()
                    except ValueError as err:
                        st.error(str(err))

        chart_df = pd.DataFrame(
            {
                "Status": list(filtered_stats["status_totals"].keys()),
                "Total Value (USD)": list(filtered_stats["status_totals"].values()),
            }
        ).set_index("Status")
        st.subheader("Filtered Order Value by Status (USD)")
        st.bar_chart(chart_df)
    else:
        st.warning("No orders match your search and filter criteria.")

    st.divider()

    tab_add, tab_edit, tab_delete = st.tabs(["➕ Add Order", "✏️ Edit Order & History", "🗑️ Delete Order"])

    with tab_add:
        with st.expander("➕ Quick Add New Customer, Supplier, or Carrier (if not in list)"):
            q1, q2, q3 = st.tabs(["New Customer", "New Supplier", "New Carrier"])
            with q1:
                with st.form("quick_add_cust", clear_on_submit=True):
                    qc_name = st.text_input("Customer Name *")
                    qc_email = st.text_input("Email")
                    qc_phone = st.text_input("Phone")
                    qc_addr = st.text_input("Address")
                    if st.form_submit_button("Save New Customer"):
                        try:
                            cid = add_customer(qc_name, qc_email, qc_phone, qc_addr, db_path=db_path)
                            st.success(f"Customer #{cid} ('{qc_name.strip()}') added! You can select them below.")
                            st.rerun()
                        except ValueError as err:
                            st.error(str(err))
            with q2:
                with st.form("quick_add_supp", clear_on_submit=True):
                    qs_name = st.text_input("Supplier Name *")
                    qs_contact = st.text_input("Contact Person")
                    qs_email = st.text_input("Email")
                    qs_phone = st.text_input("Phone")
                    qs_addr = st.text_input("Address")
                    if st.form_submit_button("Save New Supplier"):
                        try:
                            sid = add_supplier(qs_name, qs_contact, qs_email, qs_phone, qs_addr, db_path=db_path)
                            st.success(f"Supplier #{sid} ('{qs_name.strip()}') added! You can select them below.")
                            st.rerun()
                        except ValueError as err:
                            st.error(str(err))
            with q3:
                with st.form("quick_add_carr", clear_on_submit=True):
                    qcr_name = st.text_input("Carrier Name *")
                    qcr_phone = st.text_input("Phone")
                    qcr_url = st.text_input("Tracking URL")
                    if st.form_submit_button("Save New Carrier"):
                        try:
                            crid = add_carrier(qcr_name, qcr_phone, qcr_url, db_path=db_path)
                            st.success(f"Carrier #{crid} ('{qcr_name.strip()}') added! You can select them below.")
                            st.rerun()
                        except ValueError as err:
                            st.error(str(err))

        if not customers or not suppliers:
            st.warning("Please add at least one Customer and one Supplier above (or in the sidebar tabs) before creating an order.")
        else:
            with st.form("add_order_form", clear_on_submit=True):
                col_a, col_b, col_c = st.columns(3)
                item_name = col_a.text_input("Item Name *")
                quantity = col_b.number_input("Quantity *", step=1, value=1)
                unit_price = col_c.number_input("Unit Price (USD) *", step=1.0, value=10.0)

                col_d, col_e, col_f = st.columns(3)
                cust_map = {f"{c['name']} (#{c['customer_id']})": c["customer_id"] for c in customers}
                supp_map = {f"{s['name']} (#{s['supplier_id']})": s["supplier_id"] for s in suppliers}
                carr_map = {"Unassigned": None}
                for cr in carriers:
                    carr_map[f"{cr['name']} (#{cr['carrier_id']})"] = cr["carrier_id"]

                cust_choice = col_d.selectbox("Customer *", list(cust_map.keys()))
                supp_choice = col_e.selectbox("Supplier *", list(supp_map.keys()))
                carr_choice = col_f.selectbox("Carrier", list(carr_map.keys()))

                col_g, col_h, col_i = st.columns(3)
                order_date_val = col_g.date_input("Order Date *", value=date.today())
                expected_date_val = col_h.date_input("Expected Delivery Date", value=date.today())
                status_val = col_i.selectbox("Status *", list(ALLOWED_STATUSES))

                submitted = st.form_submit_button("Add Order")
                if submitted:
                    try:
                        new_id = add_order(
                            item_name=item_name,
                            quantity=int(quantity),
                            unit_price=float(unit_price),
                            order_date=order_date_val.isoformat(),
                            expected_delivery_date=expected_date_val.isoformat(),
                            status=status_val,
                            customer_id=cust_map[cust_choice],
                            supplier_id=supp_map[supp_choice],
                            carrier_id=carr_map[carr_choice],
                            db_path=db_path,
                        )
                        st.success(f"Order #{new_id} ('{item_name.strip()}') added successfully.")
                        st.rerun()
                    except ValueError as err:
                        st.error(str(err))

    with tab_edit:
        all_active = get_orders(include_deleted=False, db_path=db_path)
        if not all_active:
            st.info("No active orders available to edit.")
        else:
            order_choices = {
                f"#{o['order_id']} — {o['item_name']} ({o['customer_name']})": o for o in all_active
            }
            selected_label = st.selectbox("Select Order to Edit", list(order_choices.keys()))
            selected_order = order_choices[selected_label]

            cust_map = {f"{c['name']} (#{c['customer_id']})": c["customer_id"] for c in customers}
            supp_map = {f"{s['name']} (#{s['supplier_id']})": s["supplier_id"] for s in suppliers}
            carr_map = {"Unassigned": None}
            for cr in carriers:
                carr_map[f"{cr['name']} (#{cr['carrier_id']})"] = cr["carrier_id"]

            cust_keys = list(cust_map.keys())
            supp_keys = list(supp_map.keys())
            carr_keys = list(carr_map.keys())

            cust_idx = next((i for i, k in enumerate(cust_keys) if cust_map[k] == selected_order["customer_id"]), 0)
            supp_idx = next((i for i, k in enumerate(supp_keys) if supp_map[k] == selected_order["supplier_id"]), 0)
            carr_idx = next((i for i, k in enumerate(carr_keys) if carr_map[k] == selected_order["carrier_id"]), 0)

            with st.form("edit_order_form"):
                col_a, col_b, col_c = st.columns(3)
                e_item = col_a.text_input("Item Name *", value=selected_order["item_name"])
                e_qty = col_b.number_input("Quantity *", step=1, value=int(selected_order["quantity"]))
                e_price = col_c.number_input(
                    "Unit Price (USD) *", step=1.0, value=float(selected_order["unit_price"])
                )

                col_d, col_e, col_f = st.columns(3)
                e_cust = col_d.selectbox("Customer *", cust_keys, index=cust_idx)
                e_supp = col_e.selectbox("Supplier *", supp_keys, index=supp_idx)
                e_carr = col_f.selectbox("Carrier", carr_keys, index=carr_idx)

                col_g, col_h, col_i = st.columns(3)
                e_odate = col_g.date_input("Order Date *", value=date.fromisoformat(selected_order["order_date"]))
                exp_default = (
                    date.fromisoformat(selected_order["expected_delivery_date"])
                    if selected_order["expected_delivery_date"]
                    else date.today()
                )
                e_edate = col_h.date_input("Expected Delivery Date", value=exp_default)
                e_status = col_i.selectbox(
                    "Status *", list(ALLOWED_STATUSES), index=ALLOWED_STATUSES.index(selected_order["status"])
                )
                e_note = st.text_input("Status Change Note (optional)", placeholder="e.g. Handed over to courier")

                if st.form_submit_button("Save Changes"):
                    try:
                        update_order(
                            order_id=selected_order["order_id"],
                            item_name=e_item,
                            quantity=int(e_qty),
                            unit_price=float(e_price),
                            order_date=e_odate.isoformat(),
                            expected_delivery_date=e_edate.isoformat(),
                            status=e_status,
                            customer_id=cust_map[e_cust],
                            supplier_id=supp_map[e_supp],
                            carrier_id=carr_map[e_carr],
                            status_note=e_note,
                            db_path=db_path,
                        )
                        st.success(f"Order #{selected_order['order_id']} updated successfully.")
                        st.rerun()
                    except ValueError as err:
                        st.error(str(err))

            with st.expander("Delivery & Status History"):
                hist = get_order_history(selected_order["order_id"], db_path=db_path)
                if hist:
                    st.dataframe(pd.DataFrame(hist), use_container_width=True, hide_index=True)
                else:
                    st.info("No status history recorded for this order.")

    with tab_delete:
        all_active = get_orders(include_deleted=False, db_path=db_path)
        if not all_active:
            st.info("No active orders available to delete.")
        else:
            del_choices = {
                f"#{o['order_id']} — {o['item_name']} ({o['customer_name']})": o["order_id"] for o in all_active
            }
            del_label = st.selectbox("Select Order to Delete", list(del_choices.keys()))
            del_id = del_choices[del_label]
            confirm_del = st.checkbox(f"I confirm I want to move Order #{del_id} to Deleted Orders.")
            if st.button("Delete Order", type="primary"):
                if not confirm_del:
                    st.warning("Please check the confirmation box before deleting.")
                else:
                    try:
                        soft_delete_order(del_id, db_path=db_path)
                        st.success(f"Order #{del_id} moved to Deleted Orders.")
                        st.rerun()
                    except ValueError as err:
                        st.error(str(err))


# ==================== CUSTOMERS ====================
elif page == "Customers":
    st.title("Customers")
    customers = get_customers(db_path=db_path)
    if customers:
        st.dataframe(pd.DataFrame(customers), use_container_width=True, hide_index=True)
    else:
        st.info("No customers yet.")

    st.subheader("Add New Customer")
    with st.form("add_customer_form", clear_on_submit=True):
        name = st.text_input("Customer Name *")
        email = st.text_input("Email")
        phone = st.text_input("Phone")
        address = st.text_input("Address")
        if st.form_submit_button("Add Customer"):
            try:
                cid = add_customer(name, email, phone, address, db_path=db_path)
                st.success(f"Customer #{cid} ('{name.strip()}') added.")
                st.rerun()
            except ValueError as err:
                st.error(str(err))


# ==================== SUPPLIERS ====================
elif page == "Suppliers":
    st.title("Suppliers")
    suppliers = get_suppliers(db_path=db_path)
    if suppliers:
        st.dataframe(pd.DataFrame(suppliers), use_container_width=True, hide_index=True)
    else:
        st.info("No suppliers yet.")

    st.subheader("Add New Supplier")
    with st.form("add_supplier_form", clear_on_submit=True):
        name = st.text_input("Supplier Name *")
        contact_name = st.text_input("Contact Person")
        email = st.text_input("Email")
        phone = st.text_input("Phone")
        address = st.text_input("Address")
        if st.form_submit_button("Add Supplier"):
            try:
                sid = add_supplier(name, contact_name, email, phone, address, db_path=db_path)
                st.success(f"Supplier #{sid} ('{name.strip()}') added.")
                st.rerun()
            except ValueError as err:
                st.error(str(err))


# ==================== CARRIERS ====================
elif page == "Carriers":
    st.title("Carriers")
    carriers = get_carriers(db_path=db_path)
    if carriers:
        st.dataframe(pd.DataFrame(carriers), use_container_width=True, hide_index=True)
    else:
        st.info("No carriers yet.")

    st.subheader("Add New Carrier")
    with st.form("add_carrier_form", clear_on_submit=True):
        name = st.text_input("Carrier Name *")
        phone = st.text_input("Phone")
        tracking_url = st.text_input("Tracking URL")
        if st.form_submit_button("Add Carrier"):
            try:
                crid = add_carrier(name, phone, tracking_url, db_path=db_path)
                st.success(f"Carrier #{crid} ('{name.strip()}') added.")
                st.rerun()
            except ValueError as err:
                st.error(str(err))


# ==================== DELETED ORDERS ====================
elif page == "Deleted Orders":
    st.title("Deleted Orders Archive")
    st.caption("Deleted orders retain their original IDs and details here.")
    deleted = get_orders(include_deleted=True, db_path=db_path)
    if deleted:
        st.dataframe(format_orders_df(deleted), use_container_width=True, hide_index=True)
        rest_choices = {f"#{o['order_id']} — {o['item_name']}": o["order_id"] for o in deleted}
        rest_label = st.selectbox("Select Order to Restore", list(rest_choices.keys()))
        if st.button("Restore Order"):
            restore_order(rest_choices[rest_label], db_path=db_path)
            st.success(f"Order #{rest_choices[rest_label]} restored to active orders.")
            st.rerun()
    else:
        st.info("No deleted orders.")


# ==================== SETTINGS ====================
elif page == "Settings":
    st.title("Settings")
    modes = ["Ocean Light", "Midnight Dark", "Default (Streamlit)"]
    theme_choice = st.radio(
        "Theme Mode (saved to database)",
        modes,
        index=modes.index(st.session_state.theme_mode) if st.session_state.theme_mode in modes else 0,
    )
    if theme_choice != st.session_state.theme_mode:
        st.session_state.theme_mode = theme_choice
        set_setting("theme_mode", theme_choice, db_path=db_path)
        st.rerun()

    st.subheader("Database Configuration (for testing)")
    new_db = st.text_input("SQLite Database Filename", value=st.session_state.db_path)
    if st.button("Switch Database"):
        if new_db and new_db.strip():
            st.session_state.db_path = new_db.strip()
            init_db(st.session_state.db_path)
            st.session_state.theme_mode = get_setting("theme_mode", "Ocean Light", db_path=st.session_state.db_path)
            st.success(f"Switched to database: {st.session_state.db_path}")
            st.rerun()
        else:
            st.error("Database filename cannot be blank.")

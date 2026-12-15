# Order Tracker

A Python, Streamlit, and SQLite application for tracking customer orders, suppliers, carriers, and delivery statuses.

## Features
- **Dashboard**: Summary metrics (total orders, pending, processing, delivered, cancelled, returned, customers, suppliers, total value, average order value), status breakdown chart, recent orders table, and a quick **New Order** button.
- **Orders**: Add, view, edit (including click-a-row selection), and soft-delete orders (with confirmation); text search; combined status and customer filters; delivery status history log; calendar date inputs; and quick entity creation.
- **Customers, Suppliers, Carriers**: View and add linked records with contact information and addresses.
- **Deleted Orders**: Archive of soft-deleted orders preserving original IDs with restore option.
- **Settings**: Persistent Ocean Light / Midnight Dark / Default theme switcher (saved to SQLite) and database path selector for testing.

## Setup and Run
1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   # On Windows (if `pip` is not in PATH):
   py -m pip install -r requirements.txt
   ```
2. Populate sample data (run once for a new database):
   ```bash
   python seed_data.py
   # On Windows (if `python` is not in PATH):
   py seed_data.py
   ```
3. Run the Streamlit app:
   ```bash
   streamlit run app.py
   # On Windows (if `streamlit` is not in PATH):
   py -m streamlit run app.py
   ```

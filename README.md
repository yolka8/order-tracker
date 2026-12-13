# Order Tracker

A Python, Streamlit, and SQLite application for tracking customer orders, suppliers, carriers, and delivery statuses.

## Features
- **Dashboard**: Summary metrics (total orders, pending, processing, delivered, customers, suppliers, total value, average order value), status breakdown chart, and recent orders table.
- **Orders**: Add, view, edit, and soft-delete orders (with confirmation); text search; combined status and customer filters; delivery status history log; calendar date inputs.
- **Customers, Suppliers, Carriers**: View and add linked records with contact information and addresses.
- **Deleted Orders**: Archive of soft-deleted orders preserving original IDs with restore option.
- **Settings**: Light/Dark theme toggle and database path switcher for testing.

## Setup and Run
1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Populate sample data (run once for a new database):
   ```bash
   python seed_data.py
   ```
3. Run the Streamlit app:
   ```bash
   streamlit run app.py
   ```

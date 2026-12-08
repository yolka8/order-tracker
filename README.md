# Order Tracker

A Python, Streamlit, and SQLite application for tracking customer orders, suppliers, carriers, and delivery statuses.

## Planned Features
- **Dashboard**: Summary metrics (total orders, pending, processing, delivered, customers, suppliers) and recent orders table.
- **Orders**: Full CRUD (add, view, edit, soft-delete with confirmation), text search, combined filters, and status history log.
- **Customers, Suppliers, Carriers**: Manage linked entities with contact details and addresses.
- **Deleted Orders**: Preserve deleted order IDs and records in an archive tab.
- **Settings**: Light/dark theme preference.

## Database Schema
- `customers` (`customer_id` PK, `name`, `email`, `phone`, `address`)
- `suppliers` (`supplier_id` PK, `name`, `contact_name`, `email`, `phone`, `address`)
- `carriers` (`carrier_id` PK, `name`, `phone`, `tracking_url`)
- `orders` (`order_id` PK, `item_name`, `quantity`, `unit_price`, `order_date`, `expected_delivery_date`, `status`, `customer_id` FK, `supplier_id` FK, `carrier_id` FK, `is_deleted`, `deleted_at`)
- `order_status_history` (`history_id` PK, `order_id` FK, `old_status`, `new_status`, `changed_at`, `note`)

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

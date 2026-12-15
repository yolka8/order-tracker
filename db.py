import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = "order_tracker.db"
ALLOWED_STATUSES = (
    "Pending",
    "Processing",
    "Shipped",
    "Delivered",
    "Cancelled",
)


def get_connection(db_path: str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Create a SQLite connection with foreign keys enabled."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: str = DEFAULT_DB_PATH) -> None:
    """Create all required tables if they do not already exist."""
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS customers (
                customer_id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT,
                phone TEXT,
                address TEXT
            );
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS suppliers (
                supplier_id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                contact_name TEXT,
                email TEXT,
                phone TEXT,
                address TEXT
            );
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS carriers (
                carrier_id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                phone TEXT,
                tracking_url TEXT
            );
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS orders (
                order_id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_name TEXT NOT NULL,
                quantity INTEGER NOT NULL CHECK (quantity >= 0),
                unit_price REAL NOT NULL CHECK (unit_price >= 0),
                order_date TEXT NOT NULL,
                expected_delivery_date TEXT,
                status TEXT NOT NULL CHECK (
                    status IN ('Pending', 'Processing', 'Shipped', 'Delivered', 'Cancelled')
                ),
                customer_id INTEGER NOT NULL,
                supplier_id INTEGER NOT NULL,
                carrier_id INTEGER,
                is_deleted INTEGER NOT NULL DEFAULT 0,
                deleted_at TEXT,
                FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
                FOREIGN KEY (supplier_id) REFERENCES suppliers(supplier_id),
                FOREIGN KEY (carrier_id) REFERENCES carriers(carrier_id)
            );
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS order_status_history (
                history_id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL,
                old_status TEXT,
                new_status TEXT NOT NULL,
                changed_at TEXT NOT NULL,
                note TEXT,
                FOREIGN KEY (order_id) REFERENCES orders(order_id) ON DELETE CASCADE
            );
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            """
        )

        conn.commit()
    except sqlite3.Error:
        conn.rollback()
        raise
    finally:
        conn.close()


# --- Persistent Settings ---

def get_setting(key: str, default: str = "", db_path: str = DEFAULT_DB_PATH) -> str:
    conn = get_connection(db_path)
    try:
        row = conn.execute("SELECT value FROM settings WHERE key = ?;", (key,)).fetchone()
        return row["value"] if row else default
    finally:
        conn.close()


def set_setting(key: str, value: str, db_path: str = DEFAULT_DB_PATH) -> None:
    conn = get_connection(db_path)
    try:
        conn.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value;",
            (key, value),
        )
        conn.commit()
    except sqlite3.Error:
        conn.rollback()
        raise
    finally:
        conn.close()


# --- Customers ---

def add_customer(
    name: str,
    email: str = "",
    phone: str = "",
    address: str = "",
    db_path: str = DEFAULT_DB_PATH,
) -> int:
    if not name or not name.strip():
        raise ValueError("Customer name is required and cannot be blank.")
    conn = get_connection(db_path)
    try:
        cursor = conn.execute(
            "INSERT INTO customers (name, email, phone, address) VALUES (?, ?, ?, ?);",
            (name.strip(), email.strip(), phone.strip(), address.strip()),
        )
        conn.commit()
        return cursor.lastrowid
    except sqlite3.Error:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_customers(db_path: str = DEFAULT_DB_PATH) -> list[dict]:
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            "SELECT customer_id, name, email, phone, address FROM customers ORDER BY name;"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


# --- Suppliers ---

def add_supplier(
    name: str,
    contact_name: str = "",
    email: str = "",
    phone: str = "",
    address: str = "",
    db_path: str = DEFAULT_DB_PATH,
) -> int:
    if not name or not name.strip():
        raise ValueError("Supplier name is required and cannot be blank.")
    conn = get_connection(db_path)
    try:
        cursor = conn.execute(
            "INSERT INTO suppliers (name, contact_name, email, phone, address) VALUES (?, ?, ?, ?, ?);",
            (name.strip(), contact_name.strip(), email.strip(), phone.strip(), address.strip()),
        )
        conn.commit()
        return cursor.lastrowid
    except sqlite3.Error:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_suppliers(db_path: str = DEFAULT_DB_PATH) -> list[dict]:
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            "SELECT supplier_id, name, contact_name, email, phone, address FROM suppliers ORDER BY name;"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


# --- Carriers ---

def add_carrier(
    name: str,
    phone: str = "",
    tracking_url: str = "",
    db_path: str = DEFAULT_DB_PATH,
) -> int:
    if not name or not name.strip():
        raise ValueError("Carrier name is required and cannot be blank.")
    conn = get_connection(db_path)
    try:
        cursor = conn.execute(
            "INSERT INTO carriers (name, phone, tracking_url) VALUES (?, ?, ?);",
            (name.strip(), phone.strip(), tracking_url.strip()),
        )
        conn.commit()
        return cursor.lastrowid
    except sqlite3.Error:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_carriers(db_path: str = DEFAULT_DB_PATH) -> list[dict]:
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            "SELECT carrier_id, name, phone, tracking_url FROM carriers ORDER BY name;"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


# --- Orders ---

def validate_order_inputs(
    item_name: str,
    quantity: int,
    unit_price: float,
    order_date: str,
    expected_delivery_date: str,
    status: str,
) -> None:
    if not item_name or not item_name.strip():
        raise ValueError("Item name is required and cannot be blank.")
    if quantity is None or int(quantity) < 0:
        raise ValueError("Quantity must be 0 or higher.")
    if unit_price is None or float(unit_price) < 0:
        raise ValueError("Unit price must be 0 or higher.")
    if status not in ALLOWED_STATUSES:
        raise ValueError(f"Status must be one of: {', '.join(ALLOWED_STATUSES)}.")
    if expected_delivery_date and order_date and expected_delivery_date < order_date:
        raise ValueError("Expected delivery date cannot be earlier than the order date.")


def add_order(
    item_name: str,
    quantity: int,
    unit_price: float,
    order_date: str,
    expected_delivery_date: str,
    status: str,
    customer_id: int,
    supplier_id: int,
    carrier_id: int | None = None,
    db_path: str = DEFAULT_DB_PATH,
) -> int:
    validate_order_inputs(item_name, quantity, unit_price, order_date, expected_delivery_date, status)
    conn = get_connection(db_path)
    try:
        cursor = conn.execute(
            """
            INSERT INTO orders (
                item_name, quantity, unit_price, order_date,
                expected_delivery_date, status, customer_id, supplier_id, carrier_id
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                item_name.strip(),
                int(quantity),
                float(unit_price),
                order_date,
                expected_delivery_date,
                status,
                int(customer_id),
                int(supplier_id),
                int(carrier_id) if carrier_id is not None else None,
            ),
        )
        order_id = cursor.lastrowid
        conn.execute(
            """
            INSERT INTO order_status_history (order_id, old_status, new_status, changed_at, note)
            VALUES (?, NULL, ?, datetime('now'), ?);
            """,
            (order_id, status, "Order created"),
        )
        conn.commit()
        return order_id
    except sqlite3.Error as exc:
        conn.rollback()
        raise ValueError(f"Database error while saving order (check linked customer/supplier/carrier): {exc}") from exc
    finally:
        conn.close()


def get_orders(
    include_deleted: bool = False,
    search_text: str = "",
    status_filter: str = "All",
    customer_id: int | None = None,
    db_path: str = DEFAULT_DB_PATH,
) -> list[dict]:
    conn = get_connection(db_path)
    try:
        query = """
            SELECT
                o.order_id,
                o.item_name,
                o.quantity,
                o.unit_price,
                ROUND(o.quantity * o.unit_price, 2) AS total_price,
                o.order_date,
                o.expected_delivery_date,
                o.status,
                o.customer_id,
                o.supplier_id,
                o.carrier_id,
                o.is_deleted,
                o.deleted_at,
                c.name AS customer_name,
                s.name AS supplier_name,
                COALESCE(cr.name, 'Unassigned') AS carrier_name
            FROM orders o
            JOIN customers c ON o.customer_id = c.customer_id
            JOIN suppliers s ON o.supplier_id = s.supplier_id
            LEFT JOIN carriers cr ON o.carrier_id = cr.carrier_id
            WHERE o.is_deleted = ?
        """
        params: list = [1 if include_deleted else 0]

        if search_text and search_text.strip():
            like_term = f"%{search_text.strip()}%"
            query += " AND (o.item_name LIKE ? OR c.name LIKE ? OR s.name LIKE ?)"
            params.extend([like_term, like_term, like_term])

        if status_filter and status_filter != "All":
            query += " AND o.status = ?"
            params.append(status_filter)

        if customer_id is not None:
            query += " AND o.customer_id = ?"
            params.append(int(customer_id))

        query += " ORDER BY o.order_date DESC, o.order_id DESC;"
        rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def update_order(
    order_id: int,
    item_name: str,
    quantity: int,
    unit_price: float,
    order_date: str,
    expected_delivery_date: str,
    status: str,
    customer_id: int,
    supplier_id: int,
    carrier_id: int | None = None,
    status_note: str = "",
    db_path: str = DEFAULT_DB_PATH,
) -> None:
    validate_order_inputs(item_name, quantity, unit_price, order_date, expected_delivery_date, status)
    conn = get_connection(db_path)
    try:
        current = conn.execute(
            "SELECT status FROM orders WHERE order_id = ?;", (int(order_id),)
        ).fetchone()
        if not current:
            raise ValueError(f"Order #{order_id} does not exist.")

        old_status = current["status"]
        conn.execute(
            """
            UPDATE orders
            SET item_name = ?, quantity = ?, unit_price = ?, order_date = ?,
                expected_delivery_date = ?, status = ?, customer_id = ?,
                supplier_id = ?, carrier_id = ?
            WHERE order_id = ?;
            """,
            (
                item_name.strip(),
                int(quantity),
                float(unit_price),
                order_date,
                expected_delivery_date,
                status,
                int(customer_id),
                int(supplier_id),
                int(carrier_id) if carrier_id is not None else None,
                int(order_id),
            ),
        )
        if old_status != status or (status_note and status_note.strip()):
            conn.execute(
                """
                INSERT INTO order_status_history (order_id, old_status, new_status, changed_at, note)
                VALUES (?, ?, ?, datetime('now'), ?);
                """,
                (int(order_id), old_status, status, status_note.strip() or "Status updated"),
            )
        conn.commit()
    except sqlite3.Error as exc:
        conn.rollback()
        raise ValueError(f"Database error while updating order: {exc}") from exc
    finally:
        conn.close()


def bulk_update_order_status(
    order_ids: list[int],
    new_status: str,
    note: str = "Bulk status update",
    db_path: str = DEFAULT_DB_PATH,
) -> int:
    """Update status for multiple selected orders and log each change."""
    if not order_ids:
        raise ValueError("No orders selected.")
    if new_status not in ALLOWED_STATUSES:
        raise ValueError(f"Status must be one of: {', '.join(ALLOWED_STATUSES)}.")

    conn = get_connection(db_path)
    updated_count = 0
    try:
        for oid in order_ids:
            row = conn.execute(
                "SELECT status FROM orders WHERE order_id = ? AND is_deleted = 0;",
                (int(oid),),
            ).fetchone()
            if not row:
                continue
            old_status = row["status"]
            conn.execute(
                "UPDATE orders SET status = ? WHERE order_id = ?;",
                (new_status, int(oid)),
            )
            if old_status != new_status:
                conn.execute(
                    """
                    INSERT INTO order_status_history (order_id, old_status, new_status, changed_at, note)
                    VALUES (?, ?, ?, datetime('now'), ?);
                    """,
                    (int(oid), old_status, new_status, note.strip() or "Bulk status update"),
                )
            updated_count += 1
        conn.commit()
        return updated_count
    except sqlite3.Error as exc:
        conn.rollback()
        raise ValueError(f"Database error during bulk update: {exc}") from exc
    finally:
        conn.close()


def soft_delete_order(order_id: int, db_path: str = DEFAULT_DB_PATH) -> None:
    """Move an order to Deleted Orders while preserving its ID and history."""
    conn = get_connection(db_path)
    try:
        cur = conn.execute(
            """
            UPDATE orders
            SET is_deleted = 1, deleted_at = datetime('now')
            WHERE order_id = ? AND is_deleted = 0;
            """,
            (int(order_id),),
        )
        if cur.rowcount == 0:
            raise ValueError(f"Active order #{order_id} not found.")
        conn.commit()
    except sqlite3.Error:
        conn.rollback()
        raise
    finally:
        conn.close()


def restore_order(order_id: int, db_path: str = DEFAULT_DB_PATH) -> None:
    """Restore a soft-deleted order back to active orders."""
    conn = get_connection(db_path)
    try:
        conn.execute(
            "UPDATE orders SET is_deleted = 0, deleted_at = NULL WHERE order_id = ?;",
            (int(order_id),),
        )
        conn.commit()
    except sqlite3.Error:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_order_history(order_id: int, db_path: str = DEFAULT_DB_PATH) -> list[dict]:
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            """
            SELECT history_id, old_status, new_status, changed_at, note
            FROM order_status_history
            WHERE order_id = ?
            ORDER BY history_id DESC;
            """,
            (int(order_id),),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = "order_tracker.db"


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
                status TEXT NOT NULL CHECK (status IN ('Pending', 'Processing', 'Shipped', 'Delivered')),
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

        conn.commit()
    except sqlite3.Error:
        conn.rollback()
        raise
    finally:
        conn.close()


def add_customer(
    name: str,
    email: str = "",
    phone: str = "",
    address: str = "",
    db_path: str = DEFAULT_DB_PATH,
) -> int:
    """Insert a new customer and return its customer_id."""
    if not name or not name.strip():
        raise ValueError("Customer name cannot be empty.")

    conn = get_connection(db_path)
    try:
        cursor = conn.execute(
            """
            INSERT INTO customers (name, email, phone, address)
            VALUES (?, ?, ?, ?);
            """,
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
    """Return all customers ordered by name."""
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            "SELECT customer_id, name, email, phone, address FROM customers ORDER BY name;"
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def add_supplier(
    name: str,
    contact_name: str = "",
    email: str = "",
    phone: str = "",
    address: str = "",
    db_path: str = DEFAULT_DB_PATH,
) -> int:
    """Insert a new supplier and return its supplier_id."""
    if not name or not name.strip():
        raise ValueError("Supplier name cannot be empty.")

    conn = get_connection(db_path)
    try:
        cursor = conn.execute(
            """
            INSERT INTO suppliers (name, contact_name, email, phone, address)
            VALUES (?, ?, ?, ?, ?);
            """,
            (name.strip(), contact_name.strip(), email.strip(), phone.strip(), address.strip()),
        )
        conn.commit()
        return cursor.lastrowid
    except sqlite3.Error:
        conn.rollback()
        raise
    finally:
        conn.close()


def add_carrier(
    name: str,
    phone: str = "",
    tracking_url: str = "",
    db_path: str = DEFAULT_DB_PATH,
) -> int:
    """Insert a new carrier and return its carrier_id."""
    if not name or not name.strip():
        raise ValueError("Carrier name cannot be empty.")

    conn = get_connection(db_path)
    try:
        cursor = conn.execute(
            """
            INSERT INTO carriers (name, phone, tracking_url)
            VALUES (?, ?, ?);
            """,
            (name.strip(), phone.strip(), tracking_url.strip()),
        )
        conn.commit()
        return cursor.lastrowid
    except sqlite3.Error:
        conn.rollback()
        raise
    finally:
        conn.close()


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
    """Insert a new order linked to existing customer, supplier, and optional carrier."""
    if not item_name or not item_name.strip():
        raise ValueError("Item name cannot be empty.")
    if quantity < 0 or unit_price < 0:
        raise ValueError("Quantity and unit price must be 0 or higher.")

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
    except sqlite3.Error:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_orders(db_path: str = DEFAULT_DB_PATH) -> list[dict]:
    """Read active orders joined with customer, supplier, and carrier names."""
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            """
            SELECT
                o.order_id,
                o.item_name,
                o.quantity,
                o.unit_price,
                (o.quantity * o.unit_price) AS total_price,
                o.order_date,
                o.expected_delivery_date,
                o.status,
                c.name AS customer_name,
                s.name AS supplier_name,
                COALESCE(cr.name, 'Unassigned') AS carrier_name
            FROM orders o
            JOIN customers c ON o.customer_id = c.customer_id
            JOIN suppliers s ON o.supplier_id = s.supplier_id
            LEFT JOIN carriers cr ON o.carrier_id = cr.carrier_id
            WHERE o.is_deleted = 0
            ORDER BY o.order_date DESC, o.order_id DESC;
            """
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


if __name__ == "__main__":
    test_db = "week13_check.db"
    if Path(test_db).exists():
        Path(test_db).unlink()

    init_db(test_db)
    cid = add_customer("Amina Kassymova", "amina@example.com", "+7 701 111 2233", "Oskemen, Kazakhstan", db_path=test_db)
    sid = add_supplier("TechSupply KZ", "Marat", "sales@techsupply.kz", "+7 727 222 3344", "Almaty", db_path=test_db)
    crid = add_carrier("KazPost Express", "+7 800 080 0880", "https://post.kz", db_path=test_db)
    oid = add_order("Wireless Keyboard", 2, 45.0, "2026-12-01", "2026-12-05", "Pending", cid, sid, crid, db_path=test_db)

    print(f"Created order #{oid}:")
    for order in get_orders(test_db):
        print(order)

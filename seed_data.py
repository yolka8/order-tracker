"""Run this script once to populate sample data for a new Order Tracker database."""

from pathlib import Path
from db import DEFAULT_DB_PATH, add_carrier, add_customer, add_order, add_supplier, init_db


def seed(db_path: str = DEFAULT_DB_PATH) -> None:
    if Path(db_path).exists():
        Path(db_path).unlink()

    init_db(db_path)

    customers = [
        ("Amina Kassymova", "amina@example.com", "+7 701 111 2233", "Oskemen, Kazakhstan"),
        ("Daniyar Serikov", "daniyar@example.com", "+7 702 222 3344", "Astana, Kazakhstan"),
        ("Elena Kim", "elena@example.com", "+7 705 333 4455", "Almaty, Kazakhstan"),
        ("Timur Akhmetov", "timur@example.com", "+7 777 444 5566", "Shymkent, Kazakhstan"),
    ]
    c_ids = [add_customer(*c, db_path=db_path) for c in customers]

    suppliers = [
        ("TechSupply KZ", "Marat", "sales@techsupply.kz", "+7 727 200 1010", "Almaty, Abay Ave 50"),
        ("OfficePro", "Svetlana", "info@officepro.kz", "+7 717 300 2020", "Astana, Kabanbay Batyr 12"),
        ("NordicElectronics", "Alexey", "orders@nordic.kz", "+7 723 400 3030", "Oskemen, Satpayev 88"),
    ]
    s_ids = [add_supplier(*s, db_path=db_path) for s in suppliers]

    carriers = [
        ("KazPost Express", "+7 800 080 0880", "https://post.kz"),
        ("CDEK Kazakhstan", "+7 727 355 0000", "https://cdek.kz"),
        ("DHL Express", "+7 727 258 8588", "https://dhl.com"),
    ]
    cr_ids = [add_carrier(*cr, db_path=db_path) for cr in carriers]

    orders = [
        ("Wireless Keyboard", 2, 45.0, "2026-11-20", "2026-11-25", "Delivered", c_ids[0], s_ids[0], cr_ids[0]),
        ("Ergonomic Mouse", 3, 32.5, "2026-11-22", "2026-11-27", "Delivered", c_ids[1], s_ids[0], cr_ids[1]),
        ("27-inch Monitor", 1, 290.0, "2026-11-24", "2026-11-30", "Delivered", c_ids[2], s_ids[2], cr_ids[2]),
        ("USB-C Hub", 4, 28.0, "2026-11-25", "2026-11-29", "Delivered", c_ids[0], s_ids[1], cr_ids[0]),
        ("Laptop Stand", 2, 39.0, "2026-11-26", "2026-12-01", "Shipped", c_ids[3], s_ids[1], cr_ids[1]),
        ("Noise-Canceling Headphones", 1, 185.0, "2026-11-28", "2026-12-03", "Shipped", c_ids[1], s_ids[2], cr_ids[2]),
        ("Desk Lamp LED", 3, 24.0, "2026-11-29", "2026-12-04", "Processing", c_ids[2], s_ids[1], cr_ids[0]),
        ("Mechanical Keyboard", 1, 110.0, "2026-11-30", "2026-12-06", "Processing", c_ids[0], s_ids[0], cr_ids[1]),
        ("Webcam HD 1080p", 2, 65.0, "2026-12-01", "2026-12-07", "Processing", c_ids[3], s_ids[2], cr_ids[0]),
        ("External SSD 1TB", 2, 95.0, "2026-12-02", "2026-12-08", "Pending", c_ids[1], s_ids[0], cr_ids[2]),
        ("HDMI Cable 2m", 5, 12.0, "2026-12-03", "2026-12-09", "Pending", c_ids[2], s_ids[1], cr_ids[0]),
        ("Office Chair Mat", 1, 48.0, "2026-12-04", "2026-12-10", "Pending", c_ids[0], s_ids[1], cr_ids[1]),
        ("Portable Charger 20000mAh", 2, 42.0, "2026-12-05", "2026-12-11", "Processing", c_ids[3], s_ids[2], cr_ids[0]),
        ("Microphone USB", 1, 78.0, "2026-12-06", "2026-12-12", "Shipped", c_ids[2], s_ids[0], cr_ids[2]),
        ("Monitor Arm Mount", 1, 56.0, "2026-12-07", "2026-12-14", "Pending", c_ids[1], s_ids[1], cr_ids[1]),
    ]

    for o in orders:
        add_order(*o, db_path=db_path)

    print(f"Seeded {len(customers)} customers, {len(suppliers)} suppliers, {len(carriers)} carriers, and {len(orders)} orders into {db_path}.")


if __name__ == "__main__":
    seed()

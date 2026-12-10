"""
BORNEO HERITAGE CAFE - DATABASE
GROUP 23

SQLite database layer for Cafe, MenuItem, Customer, Order and Payment records.
The public UML methods are db_path, connect(write) and query(sql, args).
"""

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from .catalog import seed_catalog


class CafeDatabase:
    """Creates and manages the Borneo Heritage Cafe SQLite database."""

    def __init__(self, db_path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.setup()

    @contextmanager
    def connect(self, write=False):
        """Open a connection and safely manage write transactions."""
        db = sqlite3.connect(self.db_path, timeout=15)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("PRAGMA busy_timeout = 15000")

        try:
            if write:
                db.execute("BEGIN IMMEDIATE")
            yield db
            if write:
                db.commit()
        except Exception:
            if write:
                db.rollback()
            raise
        finally:
            db.close()

    def setup(self):
        """Create all tables required by the cafe ordering system."""
        with self.connect(write=True) as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS cafes (
                    cafe_id INTEGER PRIMARY KEY,
                    name TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS menu_items (
                    item_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    cafe_id INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    price_cents INTEGER NOT NULL CHECK(price_cents >= 0),
                    stock INTEGER NOT NULL DEFAULT 0 CHECK(stock >= 0),
                    available INTEGER NOT NULL DEFAULT 1,
                    FOREIGN KEY (cafe_id) REFERENCES cafes(cafe_id)
                );

                CREATE TABLE IF NOT EXISTS customers (
                    member_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    phone TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS orders (
                    order_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    member_id TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Pending',
                    fulfillment_mode TEXT NOT NULL DEFAULT 'Takeaway',
                    table_number INTEGER,
                    total_cents INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (member_id) REFERENCES customers(member_id)
                );

                CREATE TABLE IF NOT EXISTS order_items (
                    order_item_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_id INTEGER NOT NULL,
                    item_id INTEGER NOT NULL,
                    item_name TEXT NOT NULL,
                    unit_price_cents INTEGER NOT NULL,
                    quantity INTEGER NOT NULL CHECK(quantity > 0),
                    FOREIGN KEY (order_id) REFERENCES orders(order_id),
                    FOREIGN KEY (item_id) REFERENCES menu_items(item_id)
                );

                CREATE TABLE IF NOT EXISTS payment_events (
                    payment_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_id INTEGER NOT NULL,
                    payment_method TEXT NOT NULL,
                    amount_cents INTEGER NOT NULL,
                    payment_status TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (order_id) REFERENCES orders(order_id)
                );

                CREATE INDEX IF NOT EXISTS idx_menu_cafe
                    ON menu_items(cafe_id);
                CREATE INDEX IF NOT EXISTS idx_orders_status
                    ON orders(status);
            """)

            # Add these columns if the database was created using the earlier version.
            order_columns = {
                row["name"] for row in db.execute("PRAGMA table_info(orders)")
            }
            if "fulfillment_mode" not in order_columns:
                db.execute(
                    "ALTER TABLE orders ADD COLUMN fulfillment_mode "
                    "TEXT NOT NULL DEFAULT 'Takeaway'"
                )
            if "table_number" not in order_columns:
                db.execute("ALTER TABLE orders ADD COLUMN table_number INTEGER")
            if "created_at" not in order_columns:
                db.execute(
                    "ALTER TABLE orders ADD COLUMN created_at "
                    "TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"
                )
        self.add_cafe(1, "Borneo Heritage Cafe")
        seed_catalog(self, cafe_id=1)
                
    def query(self, sql, args=()):
        """Run a SELECT query and return rows as dictionaries."""
        with self.connect() as db:
            return [dict(row) for row in db.execute(sql, args).fetchall()]

    # ---------------------------------------------------------
    # SUPPORTING DATABASE OPERATIONS
    # ---------------------------------------------------------

    def add_cafe(self, cafe_id, name):
        """Insert the cafe record if it does not already exist."""
        with self.connect(write=True) as db:
            db.execute(
                "INSERT OR IGNORE INTO cafes(cafe_id, name) VALUES (?, ?)",
                (int(cafe_id), str(name))
            )

    def add_menu_item(self, cafe_id, name, price_cents, stock, available=True):
        """Insert a menu item. Price is stored in cents (sen)."""
        if int(price_cents) < 0 or int(stock) < 0:
            raise ValueError("Price and stock cannot be negative.")

        with self.connect(write=True) as db:
            cafe = db.execute(
                "SELECT cafe_id FROM cafes WHERE cafe_id=?",
                (int(cafe_id),)
            ).fetchone()
            if cafe is None:
                raise ValueError("Cafe must be added before its menu items.")

            cursor = db.execute(
                """INSERT INTO menu_items
                   (cafe_id, name, price_cents, stock, available)
                   VALUES (?, ?, ?, ?, ?)""",
                (int(cafe_id), str(name), int(price_cents),
                 int(stock), int(bool(available)))
            )
            return cursor.lastrowid

    def save_customer(self, customer):
        """Save or update customer details."""
        with self.connect(write=True) as db:
            db.execute(
                """INSERT INTO customers(member_id, name, phone)
                   VALUES (?, ?, ?)
                   ON CONFLICT(member_id) DO UPDATE SET
                   name=excluded.name, phone=excluded.phone""",
                (customer.member_id, customer.name, customer.phone)
            )

    def save_order(self, order, customer, fulfillment=None):
        """Save an order and its lines in one database transaction."""
        mode = getattr(fulfillment, "mode", "Takeaway")
        table_number = getattr(fulfillment, "table_number", None)

        with self.connect(write=True) as db:
            db.execute(
                """INSERT INTO customers(member_id, name, phone)
                   VALUES (?, ?, ?)
                   ON CONFLICT(member_id) DO UPDATE SET
                   name=excluded.name, phone=excluded.phone""",
                (customer.member_id, customer.name, customer.phone)
            )

            cursor = db.execute(
                """INSERT INTO orders
                   (member_id, status, fulfillment_mode, table_number, total_cents)
                   VALUES (?, ?, ?, ?, ?)""",
                (customer.member_id, order._status, mode, table_number,
                 order.calculate_total())
            )
            order_id = cursor.lastrowid

            for line in order._lines:
                item = line.menu_item
                db.execute(
                    """INSERT INTO order_items
                       (order_id, item_id, item_name, unit_price_cents, quantity)
                       VALUES (?, ?, ?, ?, ?)""",
                    (order_id, item.item_id, item.name,
                     item.price_cents, line.quantity)
                )
                db.execute(
                    """UPDATE menu_items
                       SET stock=?, available=?
                       WHERE item_id=?""",
                    (item.stock, int(item.available and item.stock > 0),
                     item.item_id)
                )

        order.database_id = order_id
        return order_id

    def update_order_status(self, order):
        """Update the saved order status and total."""
        order_id = getattr(order, "database_id", None)
        if order_id is None:
            return

        with self.connect(write=True) as db:
            db.execute(
                """UPDATE orders SET status=?, total_cents=?
                   WHERE order_id=?""",
                (order._status, order.calculate_total(), order_id)
            )

    def save_payment(self, order, method, amount_cents, status="Paid"):
        """Save payment information for an existing order."""
        order_id = getattr(order, "database_id", None)
        if order_id is None:
            raise ValueError("Save the order before recording its payment.")

        with self.connect(write=True) as db:
            db.execute(
                """INSERT INTO payment_events
                   (order_id, payment_method, amount_cents, payment_status)
                   VALUES (?, ?, ?, ?)""",
                (order_id, str(method), int(amount_cents), str(status))
            )
            db.execute(
                "UPDATE orders SET status=? WHERE order_id=?",
                (order._status, order_id)
            )

    def restore_order_stock(self, order):
        """Return reserved stock when an unpaid order is cancelled."""
        with self.connect(write=True) as db:
            for line in order._lines:
                db.execute(
                    """UPDATE menu_items
                       SET stock=stock+?, available=1
                       WHERE item_id=?""",
                    (line.quantity, line.menu_item.item_id)
                )

            order_id = getattr(order, "database_id", None)
            if order_id is not None:
                db.execute(
                    "UPDATE orders SET status=? WHERE order_id=?",
                    (order._status, order_id)
                )

    def get_order_details(self, order_id):
        """Return an order and its ordered items for the order-details page."""
        orders = self.query(
            "SELECT * FROM orders WHERE order_id=?",
            (int(order_id),)
        )
        if not orders:
            return None

        items = self.query(
            """SELECT item_name, unit_price_cents, quantity
               FROM order_items WHERE order_id=? ORDER BY order_item_id""",
            (int(order_id),)
        )
        orders[0]["items"] = items
        return orders[0]
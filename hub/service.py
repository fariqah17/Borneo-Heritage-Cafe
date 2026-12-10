"""Core business rules: multi food orders, pickup/delivery.

CURRENCY: all currency values use integer sen. No actual payments or certification.
"""
# ============================================================
# BORNEO HERITAGE CAFE
# GROUP 23 - SERVICE
# ============================================================

from .models import (
    Order,
    MenuItem,
    PaymentDirectory,
    InvalidOrderError,
    PaymentError,
    Fulfillment,
)


class CafeService:
    """Connects cafe data with ordering, payment and stock workflows."""

    def __init__(self, cafe, db, payments=None):
        self.cafe = cafe
        self.payments = payments or PaymentDirectory.defaults()
        self.db = db
        
    def get_available_menu(self):
        """Return available menu records from the database."""
        rows = self.db.query(
            "SELECT item_id, cafe_id, name, price_cents, stock, available "
            "FROM menu_items WHERE available=1 AND stock>0 ORDER BY item_id",
            (),
        )
        return [MenuItem.from_row(row) for row in rows]
    
    def place_order(self, cust, order, fulfillment=None):
        """Validate and save an order, its fulfillment and its items in one transaction."""
        if cust is None or order is None:
            raise InvalidOrderError("Customer and order are required.")

        if not isinstance(order, Order):
            raise InvalidOrderError("Invalid order.")

        if order._customer is not cust:
            raise InvalidOrderError("This order does not belong to the customer.")

        if not order._lines:
            raise InvalidOrderError("Cannot place an empty order.")

        # Prevent duplicate database records if the same order is submitted twice.
        if getattr(order, "_database_order_id", None) is not None:
            return order

        if fulfillment is None:
            fulfillment = Fulfillment("Takeaway")
        if not isinstance(fulfillment, Fulfillment):
            raise InvalidOrderError("Invalid fulfillment selection.")

        mode_key = str(fulfillment.mode).strip().lower()
        if mode_key not in ("takeaway", "dine-in", "table service"):
            raise InvalidOrderError("Choose Takeaway or Dine-in.")
        fulfillment_mode = "Dine-in" if mode_key in ("dine-in", "table service") else "Takeaway"
        if fulfillment_mode == "Dine-in":
            if fulfillment.table_number is None:
                raise InvalidOrderError("A table number is required for dine-in.")
            table_number = int(fulfillment.table_number)
        else:
            table_number = None

        # Dine-in service fee is defined by the Fulfillment class in models.py.
        total = order.calculate_total() + fulfillment.delivery_fee()

        # Save customer, order, order items and stock changes atomically.
        with self.db.connect(write=True) as db:
            db.execute(
                """
                INSERT INTO customers (member_id, name, phone)
                VALUES (?, ?, ?)
                ON CONFLICT(member_id) DO UPDATE SET
                    name=excluded.name,
                    phone=excluded.phone
                """,
                (cust.member_id, cust.name, cust.phone),
            )

            cursor = db.execute(
                """
                INSERT INTO orders
                    (member_id, status, total_cents, fulfillment_mode, table_number)
                VALUES (?, ?, ?, ?, ?)
                """,
                (cust.member_id, "Awaiting Payment", total,
                 fulfillment_mode, table_number),
            )
            database_order_id = cursor.lastrowid

            for line in order._lines:
                item = line.menu_item
                row = db.execute(
                    """
                    SELECT stock, available
                    FROM menu_items
                    WHERE item_id=? AND cafe_id=?
                    """,
                    (item.item_id, item.cafe_id),
                ).fetchone()

                if row is None or not row["available"]:
                    raise InvalidOrderError("Menu item is unavailable.")
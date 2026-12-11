"""Core business rules: multi food orders, pickup/delivery.

CURRENCY: all currency values use integer sen. No actual payments or certification.
"""
# ============================================================
# BORNEO HERITAGE CAFE
# ============================================================

from .models import (
    Order,
    MenuItem,
    PaymentDirectory,
    InvalidOrderError,
    PaymentError,
    Fulfillment,
    Currency,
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
            ()
        )
        return [MenuItem.from_row(row) for row in rows]

    def place_order(self, cust, order, fulfillment=None):
        """Validate and save an order with its fulfillment and items."""

        if cust is None or order is None:
            raise InvalidOrderError("Customer and order are required.")

        if not isinstance(order, Order):
            raise InvalidOrderError("Invalid order.")

        if order._customer is not cust:
            raise InvalidOrderError("This order does not belong to the customer.")

        if not order._lines:
            raise InvalidOrderError("Cannot place an empty order.")

        if getattr(order, "database_id", None) is not None:
            return order

        if fulfillment is None:
            fulfillment = Fulfillment("Takeaway")

        if not isinstance(fulfillment, Fulfillment):
            raise InvalidOrderError("Invalid fulfillment selection.")

        mode = str(fulfillment.mode).strip().lower()

        if mode not in ("takeaway", "dine-in", "table service"):
            raise InvalidOrderError("Choose Takeaway or Dine-in.")

        if mode in ("dine-in", "table service"):
            if fulfillment.table_number is None:
                raise InvalidOrderError("A table number is required.")

        # Calculate order total including table service fee.
        total = order.calculate_total() + fulfillment.delivery_fee()

        # Save order, items and stock changes.
        self.db.save_order(order, cust, fulfillment)

        order.update_status("Awaiting Payment")

        # Store the total including fulfillment fee.
        with self.db.connect(write=True) as db:
            db.execute(
                "UPDATE orders SET status=?, total_cents=? WHERE order_id=?",
                ("Awaiting Payment", total, order.database_id)
            )

        order._database_order_id = order.database_id
        return order

    def process_payment(self, order, payment_method, amount):
        """Process a simulated payment and save the payment record."""

        if order is None:
            raise PaymentError("No order available for payment.")

        if getattr(order, "database_id", None) is None:
            raise PaymentError("Please save the order before payment.")

        if amount <= 0:
            raise PaymentError("Invalid payment amount.")

        instructions = self.payments.guidance(payment_method)

        # All payments are simulated for this project.
        order.update_status("Preparing")

        self.db.save_payment(
            order,
            payment_method,
            amount,
            status="Paid"
        )

        return (
            f"Payment method: {payment_method}\n"
            f"Amount: {Currency.format(amount)}\n"
            f"Payment status: PAID (DEMO)\n\n"
            f"{instructions}"
        )

    def update_order_status(self, order_id, status):
        """Update the status of an existing order."""

        allowed_statuses = (
            "Awaiting Payment",
            "Preparing",
            "Ready",
            "Completed",
            "Cancelled"
        )

        if status not in allowed_statuses:
            raise InvalidOrderError("Invalid order status.")

        with self.db.connect(write=True) as db:
            cursor = db.execute(
                "UPDATE orders SET status=? WHERE order_id=?",
                (status, int(order_id))
            )

            if cursor.rowcount == 0:
                raise InvalidOrderError("Order not found.")
        
        return status
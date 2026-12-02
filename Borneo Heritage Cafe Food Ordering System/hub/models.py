"""Reusable object-oriented domain classes for the Hawker Hub.

The interface does not show assessment labels. See docs/OOP_MAPPING.md for
an explanation of how the classes demonstrate the course's R1–R10 concepts.
"""
from abc import ABC, abstractmethod


class HubError(Exception):
    """Parent of all expected Hawker Hub business exceptions."""

    def __init__(self, message):
        super().__init__(message)


class ValidationError(HubError):
    """Raised for a value that violates a business rule."""

    def __init__(self, message):
        super().__init__(message)


class AvailabilityError(HubError):
    """Raised when a stall is closed or a dish is unavailable."""

    def __init__(self, message):
        super().__init__(message)


class LoyaltyError(HubError):
    """Raised for invalid members, rewards or voucher use."""

    def __init__(self, message):
        super().__init__(message)


class MenuItem:
    """Menu dish with controlled name, selling price and available stock."""

    currency = "MYR"  # shared class attribute, useful to all dishes

    def __init__(self, item_id, stall_id, name, price_cents, stock, available=True):
        self.item_id = int(item_id)
        self.stall_id = int(stall_id)
        self.name = name
        self.price_cents = price_cents
        self.stock = stock
        self.available = bool(available)

    @property
    def name(self):
        return self._name

    @name.setter
    def name(self, value):
        value = str(value).strip()
        if not 1 <= len(value) <= 90:
            raise ValidationError("Menu name must have 1–90 characters.")
        self._name = value

    @property
    def price_cents(self):
        return self._price_cents

    @price_cents.setter
    def price_cents(self, value):
        if isinstance(value, bool) or not isinstance(value, int) or not 50 <= value <= 100000:
            raise ValidationError("Selling price must be RM0.50–RM1000.00.")
        self._price_cents = value

    @property
    def stock(self):
        return self._stock

    @stock.setter
    def stock(self, value):
        if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 100000:
            raise ValidationError("Stock must be a whole number between 0 and 100000.")
        self._stock = value

    def line_total(self, quantity):
        if not isinstance(quantity, int) or not 1 <= quantity <= 20:
            raise ValidationError("Quantity must be between 1 and 20.")
        if not self.available or quantity > self.stock:
            raise AvailabilityError(f"Not enough stock for {self.name}.")
        return self.price_cents * quantity

    def as_dict(self):
        return {"id": self.item_id, "stall_id": self.stall_id,
                "name": self.name, "price_cents": self.price_cents,
                "stock": self.stock, "available": int(self.available)}

    @classmethod
    def from_row(cls, row):
        return cls(row["id"], row["stall_id"], row["name"],
                   row["price_cents"], row["stock"], row["available"])


class Stall:
    """One independent food stall participating in the shared system."""

    def __init__(self, stall_id, name, category, cuisine=""):
        self.stall_id = int(stall_id)
        self.name = name
        self.category = category
        self.cuisine = cuisine

    @property
    def name(self):
        return self._name

    @name.setter
    def name(self, value):
        value = str(value).strip()
        if not 2 <= len(value) <= 80:
            raise ValidationError("Stall name must have 2–80 characters.")
        self._name = value

    def display_name(self):
        return f"#{self.stall_id:02d} {self.name} ({self.category})"

    def is_category(self, category):
        return category == "All" or category == self.category


class Member:
    """A community member who earns points and exchanges them for vouchers."""

    points_per_rm10 = 10  # 10 points per FULL RM10 of confirmed payment

    def __init__(self, member_id, name, points=0):
        self.member_id = str(member_id).strip().upper()
        self.name = str(name).strip()
        self.points = points

    @property
    def points(self):
        return self._points

    @points.setter
    def points(self, value):
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise LoyaltyError("Points must be a non-negative whole number.")
        self._points = value

    def can_redeem(self, cost):
        return self.points >= cost

    def points_for_paid_order(self, total_cents):
        """Reward only full RM10 payment blocks: RM19.99 = 10 points."""
        return (int(total_cents) // 1000) * self.points_per_rm10


class BasketLine:
    """A single selected menu item and its quantity in a shopping basket."""

    def __init__(self, menu_item, quantity):
        self.menu_item = menu_item
        self.quantity = int(quantity)
        if not 1 <= self.quantity <= 20:
            raise ValidationError("Quantity must be 1–20 per menu item.")

    def subtotal(self):
        return self.menu_item.line_total(self.quantity)


class Basket:
    """Combines items from any participating stall into one checkout."""

    def __init__(self):
        self.lines = []

    def add(self, menu_item, quantity):
        line = BasketLine(menu_item, quantity)
        self.lines.append(line)
        return line

    def subtotal(self):
        return sum(line.subtotal() for line in self.lines)


class Fulfillment:
    """Validates whether an order is collected or delivered to a numbered table."""

    table_service_fee_cents = 200

    def __init__(self, mode, table_number=None):
        if mode not in ("Self-collection", "Table delivery"):
            raise ValidationError("Choose self-collection or table delivery.")
        self.mode = mode
        self.table_number = table_number

    @property
    def table_number(self):
        return self._table_number

    @table_number.setter
    def table_number(self, value):
        if self.mode == "Self-collection":
            self._table_number = None
            return
        try:
            n = int(value)
        except (TypeError, ValueError):
            raise ValidationError("A table number is required for delivery.") from None
        if not 1 <= n <= 80:
            raise ValidationError("Table number must be between 1 and 80.")
        self._table_number = n

    def delivery_fee(self):
        return self.table_service_fee_cents if self.mode == "Table delivery" else 0


class PaymentMethod(ABC):
    """Abstract contract for payment choices (no real processor is connected)."""

    def __init__(self, name):
        self.name = name

    @abstractmethod
    def label(self):
        """Return a clear option name for the checkout interface."""

    @abstractmethod
    def instructions(self):
        """Return instructions for demonstrating this type of payment."""


class CashPayment(PaymentMethod):
    """Cash option confirmed by a cashier in the simulation."""

    def __init__(self):
        super().__init__("Cash")

    def label(self):
        return self.name

    def instructions(self):
        return "Cash: cashier records the payment manually at the shared counter."


class DigitalPayment(PaymentMethod):
    """Intermediate payment class shared by digital simulation subclasses."""

    def __init__(self, name):
        super().__init__(name)

    def label(self):
        return self.name

    def instructions(self):
        return "Demo only: no real funds are moved; cashier confirms the simulated payment."


class DuitNowPayment(DigitalPayment):
    """DuitNow QR demonstration option."""

    def __init__(self):
        super().__init__("DuitNow QR (demo)")

    def instructions(self):
        return "DuitNow QR demo: use the sample reference; do not transfer real money."


class EWalletPayment(DigitalPayment):
    """E-wallet demonstration option."""

    def __init__(self):
        super().__init__("E-wallet (demo)")

    def instructions(self):
        return "E-wallet demo: select the mock wallet method, then ask cashier to confirm."


class CardPayment(DigitalPayment):
    """Card/digital terminal demonstration option."""

    def __init__(self):
        super().__init__("Card / digital (demo)")

    def instructions(self):
        return "Card demo: no card details are collected; cashier confirms the sample payment."


class QRPayment(DigitalPayment):
    """Generic payment QR demonstration option, separate from order-by-QR."""

    def __init__(self):
        super().__init__("QR pay (demo)")

    def instructions(self):
        return "QR payment demo: not a real bank QR; cashier confirms the sample payment."


class OnlinePayment(DigitalPayment):
    """Online transfer demonstration option."""

    def __init__(self):
        super().__init__("Online transfer (demo)")

    def instructions(self):
        return "Online transfer demo: no bank instructions or account details are provided."


class PaymentDirectory:
    """Groups different payment objects behind their common abstract interface."""

    def __init__(self, payments):
        self.payments = {p.label(): p for p in payments}

    @classmethod
    def defaults(cls):
        """Construct all supported payment types in one place."""
        return cls([CashPayment(), CardPayment(), QRPayment(),
                    DuitNowPayment(), EWalletPayment(), OnlinePayment()])

    def labels(self):
        return list(self.payments)

    def guidance(self, label):
        if label not in self.payments:
            raise ValidationError("Unknown payment option.")
        return self.payments[label].instructions()


class Currency:
    """Formats prices consistently in ringgit across UI and receipts."""

    def __init__(self, symbol="RM"):
        self.symbol = symbol

    @staticmethod
    def format(cents):
        """Return a two-decimal ringgit string for an amount in sen."""
        return f"RM {int(cents) / 100:,.2f}"


PAYMENT_DIRECTORY = PaymentDirectory.defaults()
PAYMENT_OPTIONS = PAYMENT_DIRECTORY.payments


def money(cents):
    """Small convenience wrapper around the Currency static method."""
    return Currency.format(cents)

"""domain classes for the Borneo Heritage Cafe.

The interface does not show assessment labels. See docs/OOP_MAPPING.md for
an explanation of how the classes demonstrate the course's R1–R10 concepts.
"""
# ============================================================
# BORNEO HERITAGE CAFE
# GROUP 23 - MODELS
# ============================================================

from abc import ABC, abstractmethod


# EXCEPTIONS

class CafeG23Error(Exception):
    def __init__(self, message):
        self.message = message
        super().__init__(message)


class InvalidOrderError(CafeG23Error):
    pass


class PaymentError(CafeG23Error):
    pass


# MENU ITEMS

class MenuItem:
    currency = "MYR"

    def __init__(self, item_id, cafe_id, name, price_cents, stock, available=True):
        self.item_id = item_id
        self.cafe_id = cafe_id
        self.name = name
        self.price_cents = price_cents
        self.stock = stock
        self.available = available

    @property
    def name(self):
        return self._name

    @name.setter
    def name(self, value):
        if not str(value).strip():
            raise ValueError("Name cannot be empty.")
        self._name = str(value).strip()

    @property
    def price_cents(self):
        return self._price_cents

    @price_cents.setter
    def price_cents(self, value):
        if not isinstance(value, int) or value < 0:
            raise ValueError("Price must be a non-negative integer.")
        self._price_cents = value

    @property
    def stock(self):
        return self._stock

    @stock.setter
    def stock(self, value):
        if not isinstance(value, int) or value < 0:
            raise ValueError("Stock must be a non-negative integer.")
        self._stock = value

    @classmethod
    def from_row(cls, row):
        return cls(row["item_id"], row["cafe_id"], row["name"],
                   row["price_cents"], row["stock"], row["available"])


class FoodItem(MenuItem):
    def __init__(self, item_id, cafe_id, name, price_cents, stock,
                 spice_level, available=True):
        super().__init__(item_id, cafe_id, name, price_cents, stock, available)
        self.spice_level = spice_level

    def prepare(self):
        return f"Preparing {self.name}"

    def get_price(self):
        return self.price_cents

    def end_of_day(self):
        self.available = self.stock > 0


class DrinkItem(MenuItem):
    def __init__(self, item_id, cafe_id, name, price_cents, stock,
                 is_iced, available=True):
        super().__init__(item_id, cafe_id, name, price_cents, stock, available)
        self.is_iced = is_iced

    def prepare(self):
        drink_type = "Iced" if self.is_iced else "Hot"
        return f"Preparing {drink_type} {self.name}"

    def get_price(self):
        return self.price_cents

    def end_of_day(self):
        self.available = self.stock > 0


# CAFE

class Cafe:
    def __init__(self, cafe_id, name, menu=None):
        self.cafe_id = cafe_id
        self.name = name
        self.menu = list(menu) if menu else []
        self.orders = []
        self.day = 1

    def display_menu(self):
        return [item for item in self.menu if item.available and item.stock > 0]

    def place_order(self, cust):
        return cust.place_order()

    def next_day(self):
        self.day += 1
        for item in self.menu:
            item.end_of_day()


# CUSTOMER AND ORDER

class Customer:
    def __init__(self, member_id, name, phone):
        self.member_id = str(member_id)
        self._name = name
        self._phone = phone

    @property
    def name(self):
        return self._name

    @name.setter
    def name(self, value):
        if not str(value).strip():
            raise ValueError("Customer name cannot be empty.")
        self._name = str(value).strip()

    @property
    def phone(self):
        return self._phone

    @phone.setter
    def phone(self, value):
        self._phone = str(value).strip()

    def place_order(self):
        return Order(self)

    @classmethod
    def create_customer(cls, name, ph):
        return cls(ph, name, ph)


class OrderItem:
    def __init__(self, item, qty):
        if qty <= 0:
            raise InvalidOrderError("Quantity must be greater than zero.")
        self.menu_item = item
        self.quantity = qty

    def subtotal(self):
        return self.menu_item.price_cents * self.quantity


class LoggableMixin:
    def __init__(self):
        self.activity_log = []

    def log_activity(self, msg):
        self.activity_log.append(str(msg))

    def get_log(self):
        return self.activity_log.copy()


class Order(LoggableMixin):
    order_count = 0

    def __init__(self, customer):
        super().__init__()
        Order.order_count += 1
        self._order_id = Order.order_count
        self._customer = customer
        self._lines = []
        self._status = "Pending"

    def add_item(self, item, qty):
        if not item.available or qty > item.stock:
            raise InvalidOrderError("Item is unavailable or stock is insufficient.")
        line = OrderItem(item, qty)
        self._lines.append(line)
        item.stock -= qty
        self.log_activity(f"Added {qty} x {item.name}")
        return line

    def calculate_total(self):
        return sum(line.subtotal() for line in self._lines)

    def update_status(self, status):
        self._status = status
        self.log_activity(f"Order status: {status}")


# FULFILLMENT

class Fulfillment:
    table_service_fee_cents = 200

    def __init__(self, mode, table_number=None):
        self.mode = mode
        self.table_number = table_number

    @property
    def table_number(self):
        return self._table_number

    @table_number.setter
    def table_number(self, value):
        if self.mode.lower() in ("dine-in", "table service"):
            if value is None or int(value) <= 0:
                raise ValueError("A valid table number is required.")
            self._table_number = int(value)
        else:
            self._table_number = None

    def delivery_fee(self):
        if self.mode.lower() in ("dine-in", "table service"):
            return self.table_service_fee_cents
        return 0


# PAYMENT METHODS

class Payment(ABC):
    def __init__(self, name):
        self.name = name

    @abstractmethod
    def label(self):
        pass

    @abstractmethod
    def instructions(self):
        pass


class CashPayment(Payment):
    def __init__(self):
        super().__init__("Cash")

    def label(self):
        return self.name

    def instructions(self):
        return "Pay cash at the counter."


class DigitalPayment(Payment):
    def label(self):
        return self.name

    def instructions(self):
        return "Follow the digital payment instructions."


class CardPayment(DigitalPayment):
    def __init__(self, card_no=""):
        super().__init__("Card")
        self.card_no = card_no

    def instructions(self):
        return "Pay using a debit or credit card."


class QRPayment(DigitalPayment):
    def __init__(self, qr_id=""):
        super().__init__("QR Pay")
        self.qr_id = qr_id

    def instructions(self):
        return "Scan the QR code to make payment."


class WalletPayment(DigitalPayment):
    def __init__(self, wallet_name=""):
        super().__init__("E-Wallet")
        self.wallet_name = wallet_name

    def instructions(self):
        return f"Pay using {self.wallet_name or 'your e-wallet'}."


class PaymentDirectory:
    def __init__(self, payments=None):
        self.payments = {payment.label(): payment for payment in (payments or [])}

    @classmethod
    def defaults(cls):
        return cls([CashPayment(), CardPayment(), QRPayment(), WalletPayment()])

    def guidance(self, label):
        if label not in self.payments:
            raise PaymentError("Unknown payment method.")
        return self.payments[label].instructions()


# CURRENCY

class Currency:
    symbol = "RM"

    @staticmethod
    def format(cents):
        return f"RM {cents / 100:.2f}"

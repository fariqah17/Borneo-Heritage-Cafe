# R1–R10 — lecturer's code map (not displayed in the application interface)

**The official KMK2213 requirements are not menu items or customer-facing content.** They are implemented within the code below. This is a **teaching project**, not a claim that a submission automatically satisfies all group-specific obligations.

| ID | Official minimum requirement | Where the Hawker Hub demonstrates it | How to verify |
|---|---|---|---|
| R1 | At least **8** meaningful user-defined classes and interacting objects | `hub/models.py`: `MenuItem`, `Stall`, `Member`, `Basket`, `BasketLine`, `Fulfillment`, `PaymentMethod`, `CashPayment`, `DigitalPayment`, and five digital payment subclasses; `hub/database.py`: `HubDatabase`; `hub/service.py`: `HawkerService`; `hub/visual_gui.py`: `VisualHawkerApp`; `hub/mobile.py`: `MobileServer` | A `HawkerService` creates `MenuItem`, `Basket` and `Fulfillment` instances and communicates with the database; the GUI and local web service call the same service. |
| R2 | `__init__` in every class, and at least one purposeful class attribute | Constructors are implemented for the domain classes, payment classes, application and services; `Member.points_per_rm10 = 10`, `MenuItem.currency = 'MYR'`, `Fulfillment.table_service_fee_cents = 200` | Change one class-level rule and see it shared across all relevant objects. |
| R3 | At least **3** private/protected attributes, accessed by validating `@property` getters and setters | `hub/models.py`: `MenuItem._name`, `MenuItem._price_cents`, `MenuItem._stock`, `Member._points`, `Stall._name`, `Fulfillment._table_number` | Assign invalid inputs and observe a business exception; see `tests/test_hub.py`. |
| R4 | At least one abstract base class using `abc` with **2+** abstract methods | `PaymentMethod(ABC)` declares `@abstractmethod label()` and `@abstractmethod instructions()` | Try creating `PaymentMethod` directly (not allowed), then instantiate `CashPayment()`. |
| R5 | Inheritance hierarchy of depth ≥2 with 3+ concrete subclasses; use `super()` | `PaymentMethod → DigitalPayment → DuitNowPayment`, `EWalletPayment`, `CardPayment`, `QRPayment`, `OnlinePayment`; all constructors use `super()` | Follow the constructors through the payment hierarchy. |
| R6 | Different subclasses in a single list with one method call yielding different behaviour | `PaymentDirectory.defaults()` builds a list of different `PaymentMethod` subclasses. `PaymentDirectory.__init__` loops through `p.label()`. `guidance()` calls polymorphic `instructions()` | Check how Cash and DuitNow/QR/Card descriptions differ without testing object types. |
| R7 | 1 class method and 1 static method both actively used | `PaymentDirectory.defaults()` is a `@classmethod` used to construct payment choices; `Currency.format()` is a `@staticmethod` used by `money()` in GUI and receipts. Also `MenuItem.from_row()` is a class method used by the service. | Test `PAYMENT_DIRECTORY.labels()` and `Currency.format(1234)`. |
| R8 | Custom exception hierarchy (base + 2+ children), raised/caught meaningfully; no crash on bad input | `HubError → ValidationError`, `AvailabilityError`, `LoyaltyError`; raised from properties, service and order validation; caught in `hub/visual_gui.py` and `hub/gui.py` `safe_action()` and `hub/mobile.py` HTTP handler | Try an empty cart, an invalid table, out-of-stock item or reused voucher. |
| R9 | Menu-driven console **or** Tkinter GUI separate from model classes | `hub/visual_gui.py` provides the new Tkinter kiosk (building on the separated `hub/visual_gui.py` and `hub/gui.py` staff components); `hub/mobile.py` is additional HTML web ordering. Business logic is in `hub/service.py`, domain in `hub/models.py`. | Change a GUI label without changing model classes. |
| R10 | Several `.py` modules, clear `main.py`, descriptive names, class docstrings and PEP 8 | `main.py` is the entry point; split modules `models.py`, `catalog.py`, `database.py`, `service.py`, `mobile.py`, `gui.py`, `receipt.py`. Every main class has a docstring. | Trace `Samarahan_Hawker_Hub_Launcher.ipynb → main.launch() → VisualHawkerApp → HawkerService → HubDatabase`. |

**How to keep the requirements out of the interface:** The desktop navigation contains **Discover, Order food, Checkout, Kitchen, Rewards, Menu studio, Stall admin, Reports, Scan QR**. There is no R1–R10 / OOP Tour screen. This markdown file is the separate lecturer reference.

## UML interpretation

See `docs/UML_Architecture.png` for a teaching diagram of the principal classes. It is intentionally a high-level UML overview; not every utility function or small class is shown. The abstract inheritance branch is highlighted separately from the business service relationships.

## Caveats for actual assignment submissions

- The official assignment includes **additional Group DNA and Twist Card rules**, plus OOP Tour and evidence requirements; these are **not included in this app UI**, per the teaching request. The provided R1–R10 mapping is *not* a substitute for a group's full submission requirements.
- The official full brief calls for an OOP Tour when used for final assessment; this demonstration project intentionally excludes it from the interface, as requested. Groups adapting the code for an actual graded submission must consult their lecturer about that separate requirement.
- Students must independently explain and modify code, acknowledge AI assistance as required and design a project that is not simply an unmodified copy.

# PASAR SAMA — Staff menus and reward points

This guide corresponds to the **existing** `Samarahan_Hawker_Hub_Launcher.ipynb`. Open that notebook from the extracted ZIP and run the launch cell. No new notebook is necessary.

## 1. Stall staff: unlock your own menu

1. From the top navigation, open **Stall admin**.
2. Set **Stall staff**, select your numbered stall, and enter its PIN. Each stall initially uses the **example PIN `1234`**.
3. Press **UNLOCK MENU EDITOR**. The page shows *STALL 01 · RESTRICTED ACCESS* (or your stall number).
4. Select a row to edit its **name, short description, Food/Drink type, RM selling price, stock and availability**.
5. Press **SAVE ITEM TO SHARED MENU** to update it. Press **+ NEW DISH OR DRINK** to clear the form and add a new menu choice.
6. To upload its picture, choose **EDIT MENU PHOTOS**, select the new item, then **UPLOAD PHOTO · SELECT FILE**. The system saves a resized JPG in `assets/custom_photos`.
7. Set your own 4–10 digit PIN using **CHANGE YOUR STALL PIN**, then **LOCK EDITOR**.

**Example:** Choose stall 01 → select *Classic Chicken Laksa* → change the price from `5.50` to `6.50` → Save. Reopen Order food: it should display **RM 6.50**. Changes are saved to the SQLite database; changing `hub/catalog.py` alone does not update an existing database.

**Example new drink:** choose stall 11 → press **+ NEW DISH OR DRINK** → name `Iced Roselle` → description `Chilled local roselle` → type `Drink` → price `5.50` → stock `60` → Save. Then upload a photo via Menu studio.

## 2. Management access

1. Open **Stall admin** → choose **Management** → enter initial demo PIN **`1234`**.
2. After unlocking, management can switch between stalls. Stall-only staff cannot switch to or edit another stall's products.
3. Management can update a stall's PIN; use **CHANGE MANAGEMENT PIN** to update the management PIN separately.
4. The customer ordering menu has **no access to edit or add** menu choices.

**Security scope:** These local PINs are examples for a classroom prototype. The project stores salted PBKDF2 PIN digests and uses time-limited in-memory staff sessions, but it is **not a production access-control or payment system**. Do not publish the server on the internet. Change all example PINs before any wider demonstration.

## 3. Loyalty: points after payment, not after delivery

* A member earns **10 points per full RM10 of confirmed payment**. This is calculated as `floor(paid RM / 10) × 10`.
* Example: RM9.90 → **0 pts**; RM10.00 → **10 pts**; RM19.99 → **10 pts**; RM20.00 → **20 pts**; RM126.00 → **120 pts**.
* The member must be selected at checkout **before confirming payment**. Unpaid orders award nothing; marking an order collected/delivered does **not** award points a second time.
* **Rewards** displays the member QR card, **total RM spent**, available points, a progress bar, and voucher history.

| Points used | Voucher issued | Additional benefit |
| ---: | ---: | --- |
| **100 points** | **RM10.00** | **One free eligible drink** when the basket includes a Drink item |
| **200 points** | **RM20.00** | None |
| **500 points** | **RM50.00** | None |
| **1,000 points** | **RM100.00** | None |

### Redeem and use a voucher

1. Register a member in **Rewards** or enter an existing member card ID and press **LOAD MY POINTS & VOUCHERS**.
2. When enough points are available, press **REDEEM** on the desired voucher card.
3. Copy the displayed voucher code from the member's **YOUR SAVED VOUCHERS** section.
4. Go to **Order food** → add items from any stalls → **Checkout**.
5. Enter the **same member ID** and voucher code. Confirm payment using a **demo** method.
6. The voucher is linked to one member and can be used only once. The RM10 reward additionally discounts **one lowest-priced eligible drink** if a Drink item is ordered. The discount cannot exceed the order's food/drink subtotal.

**Example:** The basket contains RM22 of food and one RM5 drink (RM27 total). An RM10 + free-drink voucher reduces the order by **RM15**; payable is **RM12**, before any table-delivery fee. The voucher is not a cash withdrawal or real payment method.

## 4. Where the features live in the code

| File | What students can inspect |
| --- | --- |
| `hub/visual_gui.py` | Staff PIN login screen, editing form, scrolling reward cards, progress and redeem buttons |
| `hub/access.py` | Hashed PIN verification and stall-limited staff sessions |
| `hub/database.py` | Additional SQLite fields: item type, spent amount, free-drink discount, stall PINs |
| `hub/service.py` | Authorization checks, add/edit menu methods, payment-triggered points and voucher use |
| `hub/models.py` | `Member.points_for_paid_order`, validation and OOP methods |
| `hub/receipt.py` | Updated member card showing spending and PDF receipt showing discounts/points |
| `hub/photos.py` | Local photo replacement and preview mapping |

To test the complete system without changing the live project database:

```bash
python -m unittest discover -s tests -v
```

## Original assignment

R1–R10 evidence stays in `docs/OOP_MAPPING.md`, outside the customer interface. The official assignment may also require additional elements beyond R1–R10; these are not automatically satisfied by this teaching prototype.

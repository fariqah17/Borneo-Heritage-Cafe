**New:** Menu studio requires an unlocked stall or management session. Open **Stall admin**, select a stall, enter its demo PIN `1234`, then choose **EDIT MENU PHOTOS**. See `STAFF_AND_REWARDS_GUIDE.md` for details.

# PASAR SAMA — Beginner visual editing guide

Use the **existing** `Samarahan_Hawker_Hub_Launcher.ipynb`. The café is a desktop Tkinter window running beside your notebook.

## 1. Replace any food or drink photo (no code needed)

1. Open the desktop app → **Menu studio**.
2. Under **STEP 1**, choose **11 · Teh Tarik Station**, or any of the 25 stalls.
3. Under **STEP 2**, choose the menu item (for example, `Teh Tarik`).
4. On the right, the application displays its current food/drink picture.
5. Click **UPLOAD PHOTO · SELECT FILE** → select a `.jpg`, `.png`, or `.webp` from your laptop.
6. The app copies, crops and resizes it into `assets/custom_photos/item_<ID>.jpg`. The original stays untouched.
7. Open **Order food** and choose the same stall: the replacement appears immediately. If Scan QR is running, refresh the phone page to see the same replacement.
8. To undo your change, return to **Menu studio** and click **Restore default picture**.

File map: `hub/photos.py` resolves each picture → `hub/visual_gui.py` displays it → `hub/mobile.py` makes it available to the local phone website. Each item is independently editable even when two items initially share a photo template.

## 2. Change the interface colour

Open `hub/visual_gui.py` and find the block near the top:

```python
CREAM='#FFF8F1'; PLUM='#351A38'; BERRY='#6D2B69'; ORANGE='#EF744E'
```

Example: change `ORANGE='#EF744E'` to `ORANGE='#E95D4C'` for darker buttons. Save the `.py` file; close the GUI; **Restart Kernel** in Jupyter; rerun the existing notebook cell. Mobile styles are in `hub/mobile_ui.html` under `:root`.

## 3. Change the title

In `hub/visual_gui.py`, search for `PASAR SAMA` inside `_create_shell`. Change the text to your own original group project name. For the printed PDF, change the header in `hub/receipt.py` as well. For the phone web page, change the heading inside `hub/mobile_ui.html`.

## 4. Change the price or stock of an existing item

Open **Stall admin** inside the GUI. Choose a stall, select a product row, enter the new selling price and stock, choose Available/Hidden, then click **Save selected dish**. The database remembers your modification after closing the application. Do **not** rely on changing the starter price formula in `hub/catalog.py` for existing data.

## 5. Choose food delivery or self-collection

Open **Checkout** and set **Receive your food** to `Self-collection` or `Table delivery`. For delivery, enter a table from `1` to `80`. The example RM2 service fee is controlled by `Fulfillment.table_service_fee_cents` inside `hub/models.py`.

## 6. Test payment choices safely

Open **Checkout** → choose `Cash`, `DuitNow QR (demo)`, `E-wallet (demo)`, `Card / digital (demo)`, `QR pay (demo)` or `Online transfer (demo)` → **PLACE ORDER & PAY**. The popup shows a sample payment, **not real bank instructions**. Cash accepts a sample received amount and computes change; digital methods show a QR with a non-bank placeholder. Press **CONFIRM DEMO PAYMENT** to continue to Kitchen. Select each stall's kitchen ticket, mark it READY, then complete the order.

## 7. QR table ordering

In **Scan QR**, select a table and click **Start QR ordering**. Connect laptop and phone to the same trusted Wi-Fi. Scan the QR with the phone's camera and open the local address. The phone page loads the same 25 stalls and menu images. It can place orders but does not process real money; the cashier confirms each order on the desktop. When testing network issues, check that the displayed address is the laptop's current LAN IP, that both devices share the network, and that the local firewall permits the test port.

## 8. How the system is connected

Existing Jupyter launcher → `main.py` → `hub/visual_gui.py` → `hub/service.py` → `hub/models.py` + `hub/database.py`. Photo editing goes through `hub/photos.py`. The phone page (`hub/mobile_ui.html`) calls the local HTTP API in `hub/mobile.py`, which talks to the **same** `HawkerService` and database. PDF receipts and member cards come from `hub/receipt.py`.

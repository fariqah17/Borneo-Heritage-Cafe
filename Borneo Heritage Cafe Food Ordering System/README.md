# PASAR SAMA — Samarahan Community Hawker Hub

**A visual, multi-stall food-court ordering prototype for teaching Python OOP in Jupyter Notebook.** It is a separate student-facing design, with a photographic desktop kiosk, matching local-phone website, photo-editing studio, simulated checkout, and the working shared-stall database.

![Pasar Sama desktop preview](docs/new_home.png)

## Open the existing project in Jupyter Notebook

1. Extract **all** files from the ZIP into a normal local folder. Do not run code from inside the ZIP.
2. Open Anaconda/Jupyter Notebook **in the extracted project folder** (the folder containing `main.py`).
3. Open the existing `Samarahan_Hawker_Hub_Launcher.ipynb`. **Do not make a new notebook.**
4. Run its existing launch cell. A separate **Tkinter desktop window** opens.
5. If a required package is missing, in Anaconda Prompt open this folder and run `pip install -r requirements.txt`; then restart the notebook kernel.
6. After making changes to a `.py` file, save it, close the desktop window, **Restart Kernel** in Jupyter, then rerun the launcher cell so Python reloads your edited modules. Images replaced from **Menu studio** can be refreshed without editing code.

**Local desktop only:** Tkinter does not display in hosted notebook environments without desktop forwarding.

## What is inside

- **25 fictional stalls** and **300 editable food and beverage choices**: halal-style, vegetarian and non-halal example categories. These groupings are not halal certification or allergen guarantees.
- New cream, plum and orange **PASAR SAMA** desktop design: Discover, Order food, Checkout, Kitchen, Rewards, Menu studio, Stall admin, Reports, Scan QR.
- Original food-photography templates bundled locally. Every dish/drink has a display picture; default pictures can repeat, and **each of the 300 individual items can receive its own replacement photo** through Menu studio.
- **One basket, multiple stalls**: kitchen tickets are grouped by stall. A customer may choose self-collection or **table delivery (1–80)**.
- **Six demo payment choices**: cash (enter received amount and calculate change), card/digital, generic QR, DuitNow QR, e-wallet and online transfer. A sample on-screen QR uses a **non-bank payload**; confirmation marks a **simulated payment event**. No actual card, DuitNow or banking transaction occurs.
- Local same-Wi-Fi **scan-to-order QR** with a responsive, photographed mobile menu and table-specific URL, plus order tracking. Mobile orders await staff simulation confirmation.
- Membership ID and **printable QR member card**, **10 points per full RM10 earned immediately after confirmed demo payment**, lifetime spending and progress, RM10/RM20/RM50/RM100 voucher cards. The RM10/100-point reward also includes one eligible drink.
- PIN-protected stall and management staff tools to **add menu dishes and drinks, change item names/descriptions, stock, price, availability and photos**, plus kitchen statuses, receipt PDFs, CSV exports and stall reports. Each stall starts with the editable demo PIN `1234`.
- **R1–R10 OOP concepts** implemented in the model/service modules and explained in `docs/OOP_MAPPING.md`, *not* shown as controls in the ordering interface.

## First demonstration

1. Open **Order food**. Choose a stall and add food; choose another stall and add a beverage. Every menu option shows a picture.
2. Open **Checkout**. Select **Table delivery**, type `12`, choose a payment choice, and click **PLACE ORDER & PAY**.
3. The separate demo payment popup displays the payable total. Choose **CONFIRM DEMO PAYMENT** (or **Leave unpaid** to confirm under Kitchen later). Cash calculates change; electronic choices show a demo QR, not a real payment code.
4. After simulated confirmation, optionally **Save receipt PDF**. **Member points are credited at this payment step.** Go to **Kitchen**, mark each stall ticket READY, then complete delivery/collection.
5. Open **Rewards** to register a member, save their QR member card, accumulate points from confirmed payments, view total spending, and exchange points for RM10/20/50/100 vouchers.
6. Open **Stall admin** and unlock a stall with the initial demo PIN `1234` (or log in as management). Add or edit a menu item, then open **Menu studio** to replace its photo with your own JPG/PNG/WebP. The original image is not overwritten.
7. Open **Scan QR**, start the trusted local ordering server, select table `12`, and scan the QR with a phone connected to the **same Wi-Fi**.

## Which files do what?

| File | Role |
|---|---|
| `Samarahan_Hawker_Hub_Launcher.ipynb` | The **existing** notebook you run in Jupyter |
| `main.py` | Launches `VisualHawkerApp` |
| `hub/visual_gui.py` | **New visual kiosk, photo studio, cart, payment demo and reward-card preview** |
| `hub/gui.py` | Shared/legacy staff controls and common GUI helper functions, adapted to new colours |
| `hub/photos.py` | Local picture selection, photo resizing, item-specific photo assignments |
| `assets/photos/` | 16 bundled illustrative dish/drink photo templates |
| `assets/custom_photos/` | Individual student-uploaded replacement images |
| `assets/photo_assignments.json` | Created after a photo is changed to record its menu-item assignment |
| `hub/mobile_ui.html` | Responsive visual phone ordering website; HTML, CSS and JS are editable |
| `hub/mobile.py` | Trusted-LAN server, QR ordering API and photo routes |
| `hub/catalog.py` | Initial seed menus for the 25 stalls (only affects a **new** database) |
| `hub/models.py` | OOP domain classes, payment subclasses and member reward-point formula |
| `hub/access.py` | Per-stall hashed demo PINs, management PIN and limited staff sessions |
| `hub/database.py` | SQLite schema and database connections |
| `hub/service.py` | Orders, stock, vouchers, kitchen records, reports and payment confirmation |
| `hub/receipt.py` | PASAR SAMA PDF receipt and QR member card |
| `docs/PHOTO_AND_DESIGN_EDITING.md` | Precise photo and design editing guide |
| `docs/STAFF_AND_REWARDS_GUIDE.md` | Staff PIN instructions, adding new menus, member spending and RM10–RM100 vouchers |
| `docs/OOP_MAPPING.md` | R1–R10 evidence map, separate from the UI |
| `tests/` | Automated checks using temporary demo databases |

**Important:** `hub/catalog.py` seeds a database **only on first creation**. For already-created items, edit price/stock in **Stall admin**. Don't delete `data/hawker_hub.sqlite3` unless intentionally resetting sample data; doing so loses existing orders and members.

## Testing

From the extracted folder: `python -m unittest discover -s tests -v`. The automated tests use temporary databases and do not change the user's main data file.

## Educational and ethical notes

This is **not** a production payment system. Payment QR codes and references are intentionally marked *simulation only*. Never send actual money or enter genuine card details. The local QR ordering server has no login/HTTPS: use it only on a trusted classroom/home Wi-Fi, and **never publish or port-forward it**.

Food photographs are generated illustrations rather than verified menu photos, and dietary labels are illustrative. For assessed university work, groups should independently understand and substantially develop their code, follow any AI-use declaration rules and accurately represent their sources. This project does **not** hide or substitute for the assignment's additional Group DNA, Twist Card or mandatory OOP Tour requirements.

## New staff and rewards walkthrough

See **`docs/STAFF_AND_REWARDS_GUIDE.md`** for exact steps to edit stall menus, add drinks, change the `1234` demonstration PIN, record points only after payment, redeem vouchers and test the free drink rule. The local PIN is **for demonstration only** and is not suitable for a public deployment.

"""Tkinter desktop application for Borneo Heritage Cafe (Group 23)."""
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import messagebox, ttk
from PIL import Image, ImageTk, ImageOps

from .database import CafeDatabase
from .mobile import MobileServer, local_ip
from .models import (
    Cafe,
    CafeG23Error,
    Currency,
    Fulfillment,
    InvalidOrderError,
    PaymentDirectory,
    PaymentError,
)
from .service import CafeService

# Borneo Heritage Cafe Colour Theme

NAVY = "#24543F"       
DARK = "#173F30"       
TEAL = "#754252"       
TEAL_LIGHT = "#F0E5E8" 
BG = "#F7F0E4"         
WHITE = "#FFFFFF"
LINE = "#E8DDC9"       
MUTED = "#786D5D"
GOLD = "#D8B46C"       
RED = "#A64D3C"
FONT = "Segoe UI"
TITLE_FONT = "Georgia"


def safe_action(callback):
    """Present expected project errors without crashing the GUI."""
    try:
        return callback()
    except (CafeG23Error, InvalidOrderError, PaymentError, ValueError, TypeError, OSError, RuntimeError) as exc:
        messagebox.showerror("Please check", str(exc))
    except Exception as exc:
        messagebox.showerror("Unexpected error", f"Something went wrong: {exc}")


class ScrollArea(tk.Frame):
    """A scrollable content container for menus, carts, and tables."""

    def __init__(self, master, background=BG, **kwargs):
        super().__init__(master, bg=background, **kwargs)
        self.canvas = tk.Canvas(self, bg=background, bd=0, highlightthickness=0)
        self.scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.inner = tk.Frame(self.canvas, bg=background)
        self.window_id = self.canvas.create_window((0, 0), anchor="nw", window=self.inner)
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")
        self.inner.bind("<Configure>", self._update_region)
        self.canvas.bind("<Configure>", self._update_width)

    def _update_region(self, _event):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _update_width(self, event):
        self.canvas.itemconfigure(self.window_id, width=event.width)


class CafeApp(tk.Tk):
    """Base desktop application for Borneo Heritage Cafe."""

    def __init__(self, db_path, asset_path, photos=None):
        super().__init__()
        if isinstance(db_path, CafeService):
            self.service = db_path
        else:
            db = CafeDatabase(db_path)
            cafe = Cafe(1, "Borneo Heritage Cafe")
            payments = PaymentDirectory.defaults()
            self.service = CafeService(cafe, db, payments)
        self.asset_path = Path(asset_path)
        self.mobile = MobileServer(self.service, photos)
        self.cart = None
        self.current_customer = None
        self.title("Borneo Heritage Cafe  |  Food Ordering System")
        self.geometry("1280x820")
        self.minsize(980, 650)
        self.configure(bg=BG)
        self.current_page = "Overview"
        self.search_var = tk.StringVar(value="")
        self.category_var = tk.StringVar(value="All")
        self.fulfillment_var = tk.StringVar(value="Takeaway")
        self.table_var = tk.StringVar(value="")
        self.customer_name_var = tk.StringVar(value="Guest")
        self.customer_phone_var = tk.StringVar(value="")
        payment_keys = list(getattr(self.service.payments, "payments", {})) or ["Cash", "Card", "QR", "Wallet"]
        self.payment_var = tk.StringVar(value=payment_keys[0])
        self.status_text = tk.StringVar(value="READY  •  Borneo Heritage Cafe")
        self._create_style()
        self._create_shell()
        self.show_page("Overview")
        self.protocol("WM_DELETE_WINDOW", self._close)

    def _create_style(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Treeview.Heading", background="#754252", foreground="#FFFFFF",
                font=(FONT, 10, "bold"), padding=8)
        style.map("Treeview", background=[("selected", "#F0E5E8")],
                foreground=[("selected", "#173F30")])
        style.configure("TCombobox", padding=7, font=(FONT, 10))

    def button(self, parent, text, action, primary=False, small=False, bg=None, **kwargs):
        col = bg or (TEAL if primary else "#edf3f4")
        fg = WHITE if primary or bg else NAVY
        return tk.Button(parent, text=text, command=action, bg=col, fg=fg,
                         font=(FONT, 9 if small else 10, "bold"),
                         activebackground="#0a706b" if primary else "#dce8e8",
                         activeforeground=WHITE if primary or bg else NAVY, padx=14, pady=9 if small else 11,
                         relief="flat", cursor="hand2", bd=0, **kwargs)

    def label(self, parent, text, size=10, color=DARK, bold=False, bg=WHITE, **kwargs):
        selected_font = TITLE_FONT if bold and size >= 14 else FONT
        return tk.Label(parent, text=text, font=(selected_font, size, "bold" if bold else "normal"),
                        fg=color, bg=bg, **kwargs)

    def entry(self, parent, textvariable=None, width=22):
        return tk.Entry(parent, textvariable=textvariable, width=width,
                        font=(FONT, 10), bg=WHITE, fg=NAVY,
                        highlightthickness=1, highlightcolor=TEAL,
                        highlightbackground=LINE, relief="flat", bd=0)

    def card(self, parent, padding=18, **kwargs):
        return tk.Frame(parent, bg=WHITE, padx=padding, pady=padding,
                        highlightbackground=LINE, highlightthickness=1, **kwargs)

    def title_block(self, parent, heading, desc):
        header = tk.Frame(parent, bg=BG)
        header.pack(fill="x", pady=(0, 18))
        self.label(header, heading, 23, NAVY, True, BG).pack(anchor="w")
        self.label(header, desc, 10, MUTED, bg=BG).pack(anchor="w", pady=(5, 0))

    def _create_shell(self):
        self.workspace = tk.Frame(self, bg=BG)
        self.workspace.pack(fill="both", expand=True)

        top = tk.Frame(self.workspace, bg=NAVY, height=75, padx=27)
        top.pack(fill="x")
        top.pack_propagate(False)

        self.label(top, "BORNEO HERITAGE CAFE", 17, WHITE, True, NAVY).pack(side="left", pady=20)
        self.label(top, "Sarawak Traditional Cuisine", 10, GOLD, bg=NAVY).pack(side="left", padx=18)
        self.label(top, "FOOD ORDERING SYSTEM", 9, WHITE, True, NAVY).pack(side="right", pady=25)

        navbar = tk.Frame(self.workspace, bg=TEAL, height=55)
        navbar.pack(fill="x")
        navbar.pack_propagate(False)

        self.nav_buttons = {}
        entries = [
            ("Overview", "01"),
            ("Explore menu", "02"),
            ("Cart & checkout", "03"),
            ("Order operations", "04"),
            ("Menu manager", "05"),
            ("QR mobile ordering", "06"),
        ]

        for name, number in entries:
            btn = tk.Button(
                navbar, text=f"{number}  {name}",
                bg=TEAL, fg=WHITE,
                activebackground=GOLD, activeforeground=DARK,
                relief="flat", bd=0,
                font=(FONT, 10, "bold"),
                cursor="hand2",
                command=lambda page=name: self.show_page(page)
            )
            btn.pack(side="left", fill="both", expand=True)
            self.nav_buttons[name] = btn

        self.page_host = tk.Frame(self.workspace, bg=BG)
        self.page_host.pack(fill="both", expand=True)

        bottom = tk.Frame(self.workspace, bg=WHITE, height=34, padx=20)
        bottom.pack(fill="x", side="bottom")

        self.label(bottom, "Borneo Heritage Cafe  •  Sarawak Traditional Cuisine", 9, MUTED).pack(side="left", pady=7)
        self.label(bottom, "All payment methods are simulated", 9, MUTED).pack(side="right", pady=7)

    def show_page(self, page):
        self.current_page = page
        for name, button in self.nav_buttons.items():
            button.configure(
            bg=GOLD if name == page else TEAL,
            fg=DARK if name == page else WHITE
            )
        for child in self.page_host.winfo_children():
            child.destroy()
        container = tk.Frame(self.page_host, bg=BG, padx=27, pady=24)
        container.pack(fill="both", expand=True)
        pages = {
            "Overview": self.page_overview,
            "Explore menu": self.page_menu,
            "Cart & checkout": self.page_cart,
            "Order operations": self.page_operations,
            "Menu manager": self.page_manager,
            "QR mobile ordering": self.page_mobile,
        }
        if page == "Overview":
            scroll = ScrollArea(container, BG)
            scroll.pack(fill="both", expand=True)
            pages[page](scroll.inner)
        else:
            pages[page](container)

    def _order_lines(self):
        if self.cart is None:
            return []
        return getattr(self.cart, "lines", getattr(self.cart, "_lines", []))

    def _order_id(self, order=None):
        target = order or self.cart
        return "-" if target is None else getattr(target, "order_id", getattr(target, "_order_id", "-"))

    def _order_status(self, order=None):
        target = order or self.cart
        return "Pending" if target is None else getattr(target, "status", getattr(target, "_status", "Pending"))

    def page_overview(self, parent):
        self.title_block(parent, "A Taste of Borneo", "Discover Sarawak dishes, local favourites and traditional heritage drinks.")
        hero = tk.Frame(parent, bg=NAVY, padx=27, pady=23)
        hero.pack(fill="x", pady=(0, 17))
        hero_photo = self.photos.image("banner_photo", size=(300, 190))
        if hero_photo:
            photo_label = tk.Label(hero, image=hero_photo, bg=NAVY)
            photo_label.image = hero_photo
            photo_label.pack(side="right", padx=15, pady=10)
            self.label(hero, "Where Tradition Meets Every Taste.", 18, WHITE, True, NAVY).pack(anchor="w")
            self.label(hero, "Explore the authentic taste of Sarawak. Browse our menu, discover local favourites, and enjoy a delightful dining experience with every order.", 10, "#F7F0E4", bg=NAVY, wraplength=900, justify="left").pack(anchor="w", pady=(8, 15))
            self.button(hero, "EXPLORE OUR MENU", lambda: self.show_page("Explore menu"), primary=True).pack(anchor="w")
    
        menu_items = self.service.get_available_menu()
        orders = getattr(self.service.cafe, "orders", [])
        completed_cents = sum(o.calculate_total() for o in orders
                              if str(self._order_status(o)).lower() in ("paid", "completed", "ready"))
        row = tk.Frame(parent, bg=BG)
        row.pack(fill="x", pady=(0, 15))
        for i, (figure, caption) in enumerate([
            (str(len(menu_items)), "AVAILABLE ITEMS"), (str(sum(getattr(m, "stock", 0) for m in menu_items)), "TOTAL STOCK"),
            (str(len(orders)), "ORDERS CREATED"), (Currency.format(completed_cents), "COMPLETED SALES"),
        ]):
            box = self.card(row)
            box.grid(row=0, column=i, sticky="nsew", padx=(0, 10) if i < 3 else 0)
            row.columnconfigure(i, weight=1)
            self.label(box, figure, 24, NAVY, True).pack(anchor="w")
            self.label(box, caption, 9, MUTED, True).pack(anchor="w", pady=(5, 0))
        lower = tk.Frame(parent, bg=BG)
        lower.pack(fill="both", expand=True)
        left = self.card(lower)
        left.pack(side="left", fill="both", expand=True, padx=(0, 12))
        self.label(left, "Discover Our Heritage Menu", 14, NAVY, True).pack(anchor="w", pady=(0, 12))
        for head, sub, hue in [
            ("SARAWAK FOOD FAVOURITES", "Discover traditional dishes made for every craving.", TEAL),
            ("LOCAL REFRESHMENTS", "Enjoy refreshing local drinks, served hot or cold.", NAVY),
            ("YOUR DINING EXPERIENCE", "Choose dine-in or takeaway to suit your preference.", GOLD)]:
            frame = tk.Frame(left, bg="#f4f8f8", padx=13, pady=10)
            frame.pack(fill="x", pady=6)
            tk.Frame(frame, width=5, bg=hue).pack(side="left", fill="y")
            text = tk.Frame(frame, bg="#f4f8f8")
            text.pack(side="left", padx=12)
            self.label(text, head, 10, hue, True, "#f4f8f8").pack(anchor="w")
            self.label(text, sub, 9, MUTED, bg="#f4f8f8").pack(anchor="w", pady=(3, 0))
        right = self.card(lower)
        right.pack(side="left", fill="both", expand=True)
        self.label(right, "How ordering works", 14, NAVY, True).pack(anchor="w", pady=(0, 14))
        for step in ["01   Explore available food and drink items", "02   Add items into your order cart",
                     "03   Choose Takeaway or Dine-in fulfillment", "04   Select Cash, Card, QR, or Wallet payment",
                     "05   Track and manage order status"]:
            self.label(right, step, 11, DARK).pack(anchor="w", pady=6)

    def page_menu(self, parent):
        self.page_explore(parent)

    def page_explore(self, parent):
        self.title_block(parent, "Explore cafe menu", "Select items to add to your order.")

    def page_cart(self, parent):
        self.title_block(parent, "Your order cart", "Adjust item quantities, choose fulfillment mode, and proceed to payment.")
        body = tk.Frame(parent, bg=BG)
        body.pack(fill="both", expand=True)
        left = self.card(body)
        left.pack(side="left", fill="both", expand=True, padx=(0, 16))
        self._cart_summary = tk.StringVar(value="RM 0.00")
        right_wrap = tk.Frame(body, bg=WHITE, width=350)
        right_wrap.pack(side="right", fill="y")
        right_wrap.pack_propagate(False)
        self.button(right_wrap, "CONFIRM & PAY", lambda: safe_action(self._payment_dialog),
                    primary=True).pack(side="bottom", fill="x", padx=18, pady=13)
        tk.Label(right_wrap, textvariable=self._cart_summary, font=(FONT, 15, "bold"),
                 fg=NAVY, bg=WHITE).pack(side="bottom", anchor="w", padx=18, pady=(0, 4))
        self.label(right_wrap, "TOTAL PAYABLE", 8, MUTED, True).pack(side="bottom", anchor="w", padx=18)
        # Fixed payment method area
        payment_frame = tk.Frame(right_wrap, bg=WHITE, padx=18, pady=6)
        payment_frame.pack(side="bottom", fill="x")
        self.label(payment_frame, "PAYMENT METHOD", 9, MUTED, True).pack(anchor="w")
        payment_keys = list(self.service.payments.payments.keys())
        self.payment_var.set(payment_keys[0] if payment_keys else "Cash")
        ttk.Combobox(payment_frame, values=payment_keys, textvariable=self.payment_var, state="readonly", width=27 ).pack(fill="x", pady=(5, 2))
        # Fixed table number area
        table_frame = tk.Frame(right_wrap, bg=WHITE, padx=18, pady=6)
        table_frame.pack(side="bottom", fill="x")
        self.label(table_frame, "TABLE NUMBER (FOR DINE-IN)",9, MUTED, True).pack(anchor="w")
        self.entry(table_frame, self.table_var).pack(fill="x", ipady=9)
        right_scroll = ScrollArea(right_wrap, WHITE)
        right_scroll.pack(fill="both", expand=True)
        right = tk.Frame(right_scroll.inner, bg=WHITE, padx=18, pady=15)
        right.pack(fill="both", expand=True)
        self.label(left, "ORDER ITEMS", 13, NAVY, True).pack(anchor="w", pady=(0, 14))
        lines_area = ScrollArea(left, WHITE)
        lines_area.pack(fill="both", expand=True)
        self._cart_lines = lines_area.inner
        self._redraw_cart()
        self.button(left, "Continue exploring menu", lambda: self.show_page("Explore menu"), small=True).pack(anchor="w", pady=(14, 0))
        self.label(right, "CHECKOUT DETAILS", 14, NAVY, True).pack(anchor="w", pady=(0, 10))
        self.label(right, "Customer name", 9, MUTED, True).pack(anchor="w", pady=(6, 2))
        self.entry(right, self.customer_name_var).pack(fill="x", ipady=9)
        self.label(right, "Fulfillment mode", 9, MUTED, True).pack(anchor="w", pady=(11, 2))
        mode_box = ttk.Combobox(right, values=["Takeaway", "Dine-in"], state="readonly", textvariable=self.fulfillment_var, width=27)
        mode_box.pack(fill="x")
        mode_box.bind("<<ComboboxSelected>>", lambda _e: self._redraw_cart())
        self.label(right, "Phone number (optional)", 9, MUTED, True).pack(anchor="w", pady=(11, 2))
        self.entry(right, self.customer_phone_var).pack(fill="x", ipady=9)
        self.label(right, "Fulfillment mode", 9, MUTED, True).pack(anchor="w", pady=(11, 2))
        mode_box = ttk.Combobox(right, values=["Takeaway", "Dine-in"], state="readonly",
                                textvariable=self.fulfillment_var, width=27)
        mode_box.pack(fill="x")
        mode_box.bind("<<ComboboxSelected>>", lambda _e: self._redraw_cart())
        tk.Frame(right, bg=LINE, height=1).pack(fill="x", pady=14)
        self.label(right, "NOTE: All payments are simulated.", 9, RED, wraplength=300, justify="left").pack(anchor="w")

    def _redraw_cart(self):
        if not hasattr(self, "_cart_lines") or not self._cart_lines.winfo_exists():
            return
        for child in self._cart_lines.winfo_children():
            child.destroy()

        lines = self._order_lines()
        total = 0
        if not lines:
            self.label(self._cart_lines, "Your cart is empty.", 10, MUTED).pack(pady=20)
        for line in lines:
            item = line.menu_item
            subtotal = line.subtotal()
            total += subtotal

            row = tk.Frame(self._cart_lines, bg=WHITE, pady=10)
            row.pack(fill="x")
            info = tk.Frame(row, bg=WHITE)
            info.pack(side="left", fill="x", expand=True)
            self.label(info, item.name, 10, NAVY, True).pack(anchor="w")
            self.label(info, f"{line.quantity} x {Currency.format(item.price_cents)}", 9, MUTED).pack(anchor="w")
            self.label(row, Currency.format(subtotal), 10, TEAL, True).pack(side="right", padx=8)

        if hasattr(self, "_cart_summary"):
            fee = 200 if self.fulfillment_var.get() == "Dine-in" else 0
            self._cart_summary.set(Currency.format(total + fee))

    def page_operations(self, parent):
        self.title_block(parent, "Order operations", "View customer orders and their current status.")
        rows = self.service.db.query(
            "SELECT order_id, member_id, status, fulfillment_mode, total_cents, created_at FROM orders ORDER BY order_id DESC"
        )
        table = ttk.Treeview(parent, columns=("ID", "Customer", "Status", "Mode", "Total", "Date"), show="headings")
        for col in ("ID", "Customer", "Status", "Mode", "Total", "Date"):
            table.heading(col, text=col)
            table.column(col, width=130)
        for order in rows:
            table.insert("", "end", values=(
                order["order_id"], order["member_id"], order["status"],
                order["fulfillment_mode"], Currency.format(order["total_cents"]),
                order["created_at"]
            ))
        table.pack(fill="both", expand=True)

    def page_manager(self, parent):
        self.title_block(parent, "Menu manager", "View the cafe menu and item availability.")
        rows = self.service.db.query(
            "SELECT item_id, name, price_cents, stock, available FROM menu_items ORDER BY name"
        )
        table = ttk.Treeview(parent, columns=("ID", "Item", "Price", "Stock", "Available"), show="headings")
        for col in ("ID", "Item", "Price", "Stock", "Available"):
            table.heading(col, text=col)
            table.column(col, width=150)
        for item in rows:
            table.insert("", "end", values=(
                item["item_id"], item["name"], Currency.format(item["price_cents"]),
                item["stock"], "Yes" if item["available"] else "No"
            ))
        table.pack(fill="both", expand=True)

    def page_mobile(self, parent):
        self.title_block(parent, "QR mobile ordering", "Scan the QR code using your phone to order.")

        port = self.mobile.start()
        address = f"http://{local_ip()}:{port}"

        panel = self.card(parent)
        panel.pack(fill="x")

        self.label(panel, "MOBILE ORDERING SERVER", 12, NAVY, True).pack(anchor="w")

        self.label(panel, address, 12, TEAL, True).pack(anchor="w", pady=10)

        try:
            import qrcode
            from PIL import ImageTk

            qr_image = qrcode.make(address)
            qr_image = qr_image.resize((220, 220))
            qr_photo = ImageTk.PhotoImage(qr_image)

            qr_label = tk.Label(panel, image=qr_photo, bg=WHITE)
            qr_label.image = qr_photo
            qr_label.pack(pady=10)

            self.label(panel, "SCAN TO ORDER", 12, NAVY, True).pack()

        except Exception as error:
            self.label(
                panel,
                f"QR Code error: {error}",
                10, RED
            ).pack()
            
        self.button(
            panel,
            "Open mobile ordering",
            lambda: webbrowser.open(address),
            primary=True
        ).pack(anchor="w", pady=10)
        
    def _notify(self, message):
        self.status_text.set(f"READY  •  {message}")

    def _close(self):
        if self.mobile.httpd is not None:
            self.mobile.stop()
        self.destroy()
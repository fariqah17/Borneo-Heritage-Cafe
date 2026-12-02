"""Tkinter desktop hub: public ordering, cashier, kitchens, membership and reports.

The application interface deliberately contains no assignment-requirement labels.
"""
import os
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from .mobile import MobileServer, local_ip
from .models import HubError, PAYMENT_OPTIONS, money
from .receipt import export_member_card, export_receipt_pdf
from .service import HawkerService, VOUCHER_TIERS

NAVY = "#14283e"
DARK = "#223a50"
TEAL = "#087f77"
TEAL_LIGHT = "#e5f4ef"
BG = "#f5f7f9"
WHITE = "#ffffff"
LINE = "#e2e9eb"
MUTED = "#647487"
GOLD = "#e0a43c"
RED = "#a64d3c"
FONT = "Segoe UI"


def safe_action(callback):
    """Present expected project errors without crashing the GUI."""
    try:
        return callback()
    except (HubError, ValueError, TypeError, OSError, RuntimeError) as exc:
        messagebox.showerror("Please check", str(exc))
    except Exception as exc:
        messagebox.showerror("Unexpected error", f"Something went wrong: {exc}")


class ScrollArea(tk.Frame):
    """A scrollable content container for long menus and lists of stalls."""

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


class HawkerApp(tk.Tk):
    """Runs a shared public ordering and staff demonstration GUI."""

    def __init__(self, db_path, asset_path):
        super().__init__()
        self.service = HawkerService(db_path)
        self.asset_path = Path(asset_path)
        self.mobile = MobileServer(self.service)
        self.title("Samarahan Community Hawker Hub  |  Shared food court")
        self.geometry("1370x870")
        self.minsize(1060, 690)
        self.configure(bg=BG)
        self.cart = {}
        self.current_page = "Overview"
        self.selected_stall = None
        self.active_category = "All"
        self.category_var = tk.StringVar(value="All")
        self.search_var = tk.StringVar(value="")
        self.fulfillment = tk.StringVar(value="Self-collection")
        self.table_var = tk.StringVar(value="")
        self.payment_var = tk.StringVar(value=list(PAYMENT_OPTIONS)[0])
        self.member_var = tk.StringVar(value="")
        self.voucher_var = tk.StringVar(value="")
        self.status_text = tk.StringVar(value="READY  •  local demonstration")
        self._images = []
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
        style.configure("Treeview", background=WHITE, fieldbackground=WHITE,
                        foreground=DARK, rowheight=34, font=(FONT, 10), borderwidth=0)
        style.configure("Treeview.Heading", background="#edf3f4", foreground=NAVY,
                        font=(FONT, 10, "bold"), padding=8)
        style.map("Treeview", background=[("selected", "#d9eee9")],
                  foreground=[("selected", NAVY)])
        style.configure("TCombobox", padding=7, font=(FONT, 10))

    def button(self, parent, text, action, primary=False, small=False, bg=None, **kwargs):
        col = bg or (TEAL if primary else "#edf3f4")
        fg = WHITE if primary or bg else NAVY
        return tk.Button(parent, text=text, command=action, bg=col, fg=fg,
                         font=(FONT, 9 if small else 10, "bold"),
                         activebackground="#0a706b" if primary else "#dce8e8",
                         activeforeground=WHITE if primary else NAVY, padx=14, pady=9 if small else 11,
                         relief="flat", cursor="hand2", bd=0, **kwargs)

    def label(self, parent, text, size=10, color=DARK, bold=False, bg=WHITE, **kwargs):
        return tk.Label(parent, text=text, font=(FONT, size, "bold" if bold else "normal"),
                        fg=color, bg=bg, **kwargs)

    def entry(self, parent, textvariable=None, width=20):
        return tk.Entry(parent, textvariable=textvariable, width=width,
                        font=(FONT, 10), bg=WHITE, fg=NAVY,
                        highlightthickness=1, highlightcolor=TEAL,
                        highlightbackground=LINE, relief="flat", bd=0)

    def card(self, parent, padding=18, **kwargs):
        result = tk.Frame(parent, bg=WHITE, padx=padding, pady=padding,
                          highlightbackground=LINE, highlightthickness=1, **kwargs)
        return result

    def title_block(self, parent, heading, desc):
        header = tk.Frame(parent, bg=BG)
        header.pack(fill="x", pady=(0, 19))
        self.label(header, heading, 23, NAVY, True, BG).pack(anchor="w")
        self.label(header, desc, 10, MUTED, bg=BG).pack(anchor="w", pady=(5, 0))

    def _create_shell(self):
        sidebar = tk.Frame(self, bg=NAVY, width=236)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        tk.Frame(sidebar, bg=TEAL, height=6).pack(fill="x")
        self.label(sidebar, "SAMARAHAN", 12, "#8fd7cd", True, NAVY).pack(anchor="w", padx=23, pady=(29, 0))
        self.label(sidebar, "HAWKER HUB", 21, WHITE, True, NAVY).pack(anchor="w", padx=22, pady=(2, 0))
        self.label(sidebar, "25 local stalls · one system", 9, "#a8c1ca", bg=NAVY).pack(anchor="w", padx=23, pady=(5, 25))
        self.nav_buttons = {}
        entries = [
            ("Overview", "01"), ("Explore stalls", "02"),
            ("Cart & checkout", "03"), ("Order operations", "04"),
            ("Members & rewards", "05"), ("Stall manager", "06"),
            ("Sales reports", "07"), ("QR mobile ordering", "08"),
        ]
        for name, number in entries:
            btn = tk.Button(sidebar, text=f"{number}   {name}", anchor="w",
                            bg=NAVY, fg="#d3e4ea", activebackground="#225166",
                            activeforeground=WHITE, relief="flat", bd=0,
                            padx=23, pady=14, font=(FONT, 10), cursor="hand2",
                            command=lambda name=name: self.show_page(name))
            btn.pack(fill="x")
            self.nav_buttons[name] = btn
        tk.Frame(sidebar, bg=NAVY).pack(fill="both", expand=True)
        self.label(sidebar, "LOCAL CLASSROOM DEMO", 8, "#91bbc2", True, NAVY).pack(anchor="w", padx=22, pady=(0, 6))
        self.label(sidebar, "No real online payments", 9, "#b1c9cf", bg=NAVY).pack(anchor="w", padx=22, pady=(0, 24))
        self.workspace = tk.Frame(self, bg=BG)
        self.workspace.pack(side="left", fill="both", expand=True)
        top = tk.Frame(self.workspace, bg=WHITE, height=72, padx=27)
        top.pack(fill="x")
        top.pack_propagate(False)
        self.label(top, "SAMARAHAN COMMUNITY FOOD COURT", 11, NAVY, True).pack(side="left", pady=21)
        self.label(top, "LIVE CLASSROOM PROTOTYPE", 9, TEAL, True).pack(side="right", pady=21)
        self.page_host = tk.Frame(self.workspace, bg=BG)
        self.page_host.pack(fill="both", expand=True)
        bottom = tk.Frame(self.workspace, bg=WHITE, height=34, padx=20)
        bottom.pack(fill="x", side="bottom")
        self.label(bottom, "25 stalls  •  300 menu items  •  prices are examples", 9, MUTED).pack(side="left", pady=7)
        self.label(bottom, "All payment methods are simulated", 9, MUTED).pack(side="right", pady=7)

    def show_page(self, page):
        self.current_page = page
        for name, button in self.nav_buttons.items():
            button.configure(bg="#215565" if name == page else NAVY,
                             fg=WHITE if name == page else "#d3e4ea")
        for child in self.page_host.winfo_children():
            child.destroy()
        container = tk.Frame(self.page_host, bg=BG, padx=27, pady=24)
        container.pack(fill="both", expand=True)
        pages = {
            "Overview": self.page_overview,
            "Explore stalls": self.page_explore,
            "Cart & checkout": self.page_cart,
            "Order operations": self.page_operations,
            "Members & rewards": self.page_members,
            "Stall manager": self.page_manager,
            "Sales reports": self.page_reports,
            "QR mobile ordering": self.page_mobile,
        }
        pages[page](container)

    def _info(self, parent, text):
        self.label(parent, text, 10, MUTED, bg=BG, wraplength=790, justify="left").pack(anchor="w", pady=8)

    def page_overview(self, parent):
        self.title_block(parent, "A community of good food", "One unified platform for every participating Samarahan hawker stall.")
        hero = tk.Frame(parent, bg=NAVY, padx=27, pady=23)
        hero.pack(fill="x", pady=(0, 17))
        self.label(hero, "One basket. Twenty-five stalls. Endless choices.", 18, WHITE, True, NAVY).pack(anchor="w")
        self.label(hero, "Browse halal-style menus, vegetarian options and non-halal stalls. Select collection or table service.",
                   10, "#bfd8dd", bg=NAVY, wraplength=920, justify="left").pack(anchor="w", pady=(8, 15))
        self.button(hero, "EXPLORE ALL STALLS", lambda: self.show_page("Explore stalls"), primary=True).pack(anchor="w")
        stats = self.service.summary()
        row = tk.Frame(parent, bg=BG)
        row.pack(fill="x", pady=(0, 15))
        for i, (figure, caption) in enumerate([
            (str(stats["stalls"]), "OPEN STALLS"), (str(stats["items"]), "MENU CHOICES"),
            (str(stats["orders"]), "ORDERS CREATED"), (money(stats["completed_sales_cents"]), "COMPLETED SALES"),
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
        self.label(left, "Explore the food court", 14, NAVY, True).pack(anchor="w", pady=(0, 12))
        categories = [("HALAL-STYLE STALLS", "Green-grilled favourites, noodles, satay and drinks", TEAL),
                      ("VEGETARIAN STALLS", "Plant-based rice bowls, soups, Indian dishes and more", "#498a54"),
                      ("NON-HALAL STALLS", "Kolo mee, roast meats, dumplings and heritage wok dishes", "#b27450")]
        for head, sub, hue in categories:
            frame = tk.Frame(left, bg="#f4f8f8", padx=13, pady=10)
            frame.pack(fill="x", pady=6)
            tk.Frame(frame, width=5, bg=hue).pack(side="left", fill="y")
            text = tk.Frame(frame, bg="#f4f8f8")
            text.pack(side="left", padx=12)
            self.label(text, head, 10, hue, True, "#f4f8f8").pack(anchor="w")
            self.label(text, sub, 9, MUTED, bg="#f4f8f8").pack(anchor="w", pady=(3, 0))
        right = self.card(lower)
        right.pack(side="left", fill="both", expand=True)
        self.label(right, "Your food journey", 14, NAVY, True).pack(anchor="w", pady=(0, 14))
        steps = ["01   Choose from any stall", "02   Put different stalls in one cart",
                 "03   Add table number or choose pickup", "04   Select a demo payment option",
                 "05   Track every stall's preparation", "06   Earn points after confirmed payment"]
        for step in steps:
            self.label(right, step, 11, DARK).pack(anchor="w", pady=6)
        self.label(right, "Dietary labels are examples, not official certifications. Confirm ingredients and preparation directly with each vendor.",
                   9, MUTED, wraplength=400, justify="left").pack(anchor="w", pady=(5, 0))

    def page_explore(self, parent):
        self.title_block(parent, "Explore food stalls", "Select any stall to see its 12 dishes. Your basket can contain items from many stalls.")
        strip = tk.Frame(parent, bg=BG)
        strip.pack(fill="x", pady=(0, 14))
        for category in ("All", "Halal", "Vegetarian", "Non-halal"):
            self.button(strip, category, lambda c=category: self._choose_category(c),
                        primary=(self.active_category == category), small=True).pack(side="left", padx=(0, 9))
        self.button(strip, f"VIEW BASKET  ({sum(self.cart.values())})",
                    lambda: self.show_page("Cart & checkout"), primary=True, small=True).pack(side="right")
        search_bar = tk.Frame(parent, bg=BG)
        search_bar.pack(fill="x", pady=(0, 15))
        self.label(search_bar, "SEARCH STALL OR FOOD", 9, MUTED, True, BG).pack(side="left", padx=(0, 10))
        field = self.entry(search_bar, self.search_var, width=38)
        field.pack(side="left", ipady=9, padx=(0, 8))
        self.button(search_bar, "Find", self._render_explore, small=True).pack(side="left")
        body = tk.Frame(parent, bg=BG)
        body.pack(fill="both", expand=True)
        self.stall_pane = ScrollArea(body, BG)
        self.stall_pane.pack(side="left", fill="both", expand=True, padx=(0, 14))
        self.menu_pane = ScrollArea(body, WHITE, width=350)
        self.menu_pane.pack(side="right", fill="y")
        self.menu_pane.pack_propagate(False)
        self._render_explore()

    def _choose_category(self, category):
        self.active_category = category
        self.show_page("Explore stalls")

    def _render_explore(self):
        if not hasattr(self, "stall_pane") or not self.stall_pane.winfo_exists():
            return
        for child in self.stall_pane.inner.winfo_children():
            child.destroy()
        term = self.search_var.get().strip().lower()
        stalls = self.service.stalls(self.active_category)
        if term:
            menu_matches = {m["stall_id"] for m in self.service.items(query=term)}
            stalls = [s for s in stalls if term in s["name"].lower() or s["id"] in menu_matches]
        self._stall_cards = []
        for i, stall in enumerate(stalls):
            card = self.card(self.stall_pane.inner, padding=13)
            card.grid(row=i // 2, column=i % 2, sticky="nsew", padx=6, pady=6)
            self.stall_pane.inner.columnconfigure(i % 2, weight=1)
            hue = {"Halal": TEAL, "Vegetarian": "#498a54", "Non-halal": "#b27450"}[stall["category"]]
            tag = tk.Frame(card, bg=hue, height=5)
            tag.pack(fill="x", pady=(0, 11))
            self.label(card, f"STALL {stall['id']:02d}   •   {stall['category']}", 9, hue, True).pack(anchor="w")
            self.label(card, stall["name"], 12, NAVY, True, wraplength=220, justify="left").pack(anchor="w", pady=(8, 4))
            self.label(card, stall["cuisine"], 9, MUTED, wraplength=210, justify="left").pack(anchor="w")
            self.button(card, "View 12 menu items", lambda s=stall: self._open_stall(s),
                        small=True, primary=self.selected_stall == stall["id"]).pack(anchor="w", pady=(12, 0))
        if not stalls:
            self.label(self.stall_pane.inner, "No matching stalls. Try another name.", 12, MUTED, bg=BG).pack(pady=30)
        if self.selected_stall is None or not any(s["id"] == self.selected_stall for s in stalls):
            if stalls:
                self._open_stall(stalls[0])
        else:
            self._open_stall(next(s for s in stalls if s["id"] == self.selected_stall))

    def _open_stall(self, stall):
        self.selected_stall = stall["id"]
        for child in self.menu_pane.inner.winfo_children():
            child.destroy()
        pane = self.menu_pane.inner
        self.label(pane, f"STALL {stall['id']:02d}", 10, TEAL, True).pack(anchor="w", padx=16, pady=(19, 4))
        self.label(pane, stall["name"], 16, NAVY, True,
                   wraplength=310, justify="left").pack(anchor="w", padx=16)
        self.label(pane, f"{stall['category']}  ·  individual stall menu", 9,
                   MUTED).pack(anchor="w", padx=16, pady=(6, 15))
        for item in self.service.items(stall_id=stall["id"]):
            card = tk.Frame(pane, bg=WHITE, padx=16, pady=10)
            card.pack(fill="x")
            self.label(card, item["name"], 10, NAVY, True, wraplength=270,
                       justify="left").pack(anchor="w")
            row = tk.Frame(card, bg=WHITE)
            row.pack(fill="x", pady=(6, 0))
            self.label(row, money(item["price_cents"]), 10, TEAL, True).pack(side="left")
            if item["available"] and item["stock"] > 0:
                self.button(row, "+ Add", lambda m=item: self._add_item(m),
                            small=True).pack(side="right")
            else:
                self.label(row, "SOLD OUT", 9, RED, True).pack(side="right")
            tk.Frame(pane, bg=LINE, height=1).pack(fill="x", padx=16)

    def _add_item(self, item):
        current = self.cart.get(item["id"], 0)
        if current >= min(20, item["stock"]):
            messagebox.showinfo("Maximum quantity", "You reached the available quantity for this dish.")
            return
        self.cart[item["id"]] = current + 1
        # Keep students focused on selecting food, not navigating on every click.
        self._notify(f"Added {item['name']} to the shared basket")

    def _notify(self, message):
        self.status_text.set(message)
        self.title(f"Samarahan Community Hawker Hub  |  {message}")
        self.after(3000, lambda: self.title("Samarahan Community Hawker Hub  |  Shared food court"))

    def page_cart(self, parent):
        self.title_block(parent, "One shared basket", "Combine dishes from different stalls, then choose pickup or delivery and a payment method.")
        body = tk.Frame(parent, bg=BG)
        body.pack(fill="both", expand=True)
        left = self.card(body)
        left.pack(side="left", fill="both", expand=True, padx=(0, 16))
        self._cart_summary = tk.StringVar(value="RM 0.00")
        right_wrap = tk.Frame(body, bg=WHITE, width=340)
        right_wrap.pack(side="right", fill="y")
        right_wrap.pack_propagate(False)
        self.button(right_wrap, "PLACE ORDER", lambda: safe_action(self._place_order),
                    primary=True).pack(side="bottom", fill="x", padx=18, pady=13)
        tk.Label(right_wrap, textvariable=self._cart_summary, font=(FONT, 15, "bold"),
                 fg=NAVY, bg=WHITE).pack(side="bottom", anchor="w", padx=18, pady=(0, 4))
        self.label(right_wrap, "ITEM SUBTOTAL", 8, MUTED, True).pack(side="bottom", anchor="w", padx=18)
        right_scroll = ScrollArea(right_wrap, WHITE)
        right_scroll.pack(fill="both", expand=True)
        right = tk.Frame(right_scroll.inner, bg=WHITE, padx=18, pady=15)
        right.pack(fill="both", expand=True)
        self.label(left, "YOUR ORDER", 13, NAVY, True).pack(anchor="w", pady=(0, 14))
        lines = ScrollArea(left, WHITE)
        lines.pack(fill="both", expand=True)
        self._cart_lines = lines.inner
        self._redraw_cart()
        self.button(left, "Continue exploring", lambda: self.show_page("Explore stalls"), small=True).pack(anchor="w", pady=(14, 0))
        self.label(right, "CHECKOUT", 14, NAVY, True).pack(anchor="w", pady=(0, 10))
        self.label(right, "Receive your food", 9, MUTED, True).pack(anchor="w", pady=(6, 2))
        ttk.Combobox(right, values=["Self-collection", "Table delivery"], state="readonly",
                     textvariable=self.fulfillment, width=27).pack(anchor="w", fill="x")
        self.label(right, "Table number (required for delivery)", 9, MUTED, True).pack(anchor="w", pady=(13, 2))
        self.entry(right, self.table_var).pack(fill="x", ipady=10)
        self.label(right, "Payment method (simulation)", 9, MUTED, True).pack(anchor="w", pady=(13, 2))
        ttk.Combobox(right, values=list(PAYMENT_OPTIONS), state="readonly",
                     textvariable=self.payment_var, width=27).pack(fill="x")
        self.label(right, "Member ID (optional)", 9, MUTED, True).pack(anchor="w", pady=(13, 2))
        self.entry(right, self.member_var).pack(fill="x", ipady=10)
        self.label(right, "Voucher code (optional)", 9, MUTED, True).pack(anchor="w", pady=(13, 2))
        self.entry(right, self.voucher_var).pack(fill="x", ipady=10)
        tk.Frame(right, bg=LINE, height=1).pack(fill="x", pady=15)
        self.label(right, "Estimated item subtotal", 9, MUTED).pack(anchor="w")
        self.label(right, "Voucher reduces subtotal. Table delivery: +RM2 per order.",
                   9, MUTED, wraplength=293, justify="left").pack(anchor="w", pady=8)
        self.label(right, "NOTE: All payments are demonstrations; no bank connection.",
                   9, RED, wraplength=290, justify="left").pack(anchor="w", pady=(3, 11))
        self.label(right, self._cart_summary.get(), 18, NAVY, True).pack(anchor="w", pady=(0, 14))

    def _redraw_cart(self):
        if not hasattr(self, "_cart_lines") or not self._cart_lines.winfo_exists():
            return
        for child in self._cart_lines.winfo_children():
            child.destroy()
        ids = list(self.cart)
        dishes = {row["id"]: row for row in self.service.items() if row["id"] in ids}
        subtotal = 0
        for item_id in ids:
            dish = dishes.get(item_id)
            if not dish:
                continue
            qty = self.cart[item_id]
            subtotal += qty * dish["price_cents"]
            line = tk.Frame(self._cart_lines, bg=WHITE, pady=12)
            line.pack(fill="x")
            left = tk.Frame(line, bg=WHITE)
            left.pack(side="left", fill="x", expand=True)
            self.label(left, dish["name"], 10, NAVY, True).pack(anchor="w")
            self.label(left, f"{dish['stall_name']}  ·  {money(dish['price_cents'])} each",
                       9, MUTED).pack(anchor="w", pady=4)
            self.label(left, money(dish["price_cents"] * qty), 10, TEAL, True).pack(anchor="w")
            self.button(line, "+", lambda i=item_id: self._change_cart(i, 1), small=True).pack(side="right", padx=4)
            self.label(line, str(qty), 10, NAVY, True).pack(side="right", padx=4)
            self.button(line, "−", lambda i=item_id: self._change_cart(i, -1), small=True).pack(side="right", padx=4)
            tk.Frame(self._cart_lines, bg=LINE, height=1).pack(fill="x")
        if not ids:
            self.label(self._cart_lines, "Your basket is empty. Explore stalls and add some food!",
                       11, MUTED, wraplength=460, justify="left").pack(anchor="w", pady=18)
        self._cart_summary.set(money(subtotal))

    def _change_cart(self, item_id, amount):
        quantity = self.cart.get(item_id, 0) + amount
        if quantity <= 0:
            self.cart.pop(item_id, None)
        elif quantity <= 20:
            self.cart[item_id] = quantity
        self._redraw_cart()

    def _place_order(self):
        choice = [{"item_id": i, "qty": q} for i, q in self.cart.items()]
        code = self.service.place_order(choice, self.fulfillment.get(),
                                        self.table_var.get(), self.payment_var.get(),
                                        self.member_var.get(), self.voucher_var.get())
        order = self.service.order(code)
        self.cart.clear()
        self.voucher_var.set("")
        messagebox.showinfo("Order received", f"Order {code} placed!\n\n"
                            f"Total: {money(order['total_cents'])}\n"
                            f"{order['fulfillment']}"
                            f"{' at table ' + str(order['table_number']) if order['table_number'] else ''}\n\n"
                            "Cashier must confirm the demonstration payment before kitchen preparation.")
        self.show_page("Order operations")

    def page_operations(self, parent):
        self.title_block(parent, "Shared order operations", "Cashier confirmation, separate stall tickets and table pickup/delivery all in one place.")
        pane = self.card(parent, padding=15)
        pane.pack(fill="both", expand=True)
        self.button(pane, "Refresh orders", lambda: self.show_page("Order operations"), small=True).pack(anchor="e", pady=(0, 9))
        columns = ("code", "date", "fulfillment", "payment", "status", "total")
        tree = ttk.Treeview(pane, columns=columns, show="headings", height=11)
        sizes = [115, 155, 180, 180, 170, 110]
        for c, size in zip(columns, sizes):
            tree.heading(c, text=c.upper())
            tree.column(c, width=size, minwidth=90, stretch=True)
        tree.pack(fill="both", expand=True)
        for order in self.service.orders():
            tree.insert("", "end", iid=order["code"], values=(
                order["code"], order["created_at"][5:],
                f"Table {order['table_number']}" if order["table_number"] else "Self-collect",
                order["payment_method"], order["status"], money(order["total_cents"])))
        self.order_tree = tree
        controls = tk.Frame(pane, bg=WHITE)
        controls.pack(fill="x", pady=12)
        self.button(controls, "Confirm demo payment", lambda: safe_action(self._confirm_payment),
                    primary=True, small=True).pack(side="left", padx=(0, 7))
        self.button(controls, "Mark selected stall READY", lambda: safe_action(self._ready_stall),
                    small=True).pack(side="left", padx=(0, 7))
        self.button(controls, "Complete collection / delivery", lambda: safe_action(self._complete),
                    small=True).pack(side="left", padx=(0, 7))
        self.button(controls, "Cancel unpaid", lambda: safe_action(self._cancel), small=True).pack(side="left")
        detail_row = tk.Frame(pane, bg=WHITE)
        detail_row.pack(fill="both", expand=True)
        self.label(detail_row, "Stall ticket", 10, NAVY, True).pack(side="left")
        self.stall_ticket_var = tk.StringVar(value="")
        self.stall_ticket_combo = ttk.Combobox(detail_row, state="readonly", width=37,
                                              textvariable=self.stall_ticket_var)
        self.stall_ticket_combo.pack(side="left", padx=14)
        self.order_details = tk.Text(pane, bg="#f4f8f8", fg=NAVY, height=7,
                                     font=("Consolas", 10), relief="flat", padx=12, pady=10,
                                     wrap="word")
        self.order_details.pack(fill="both", expand=True, pady=(9, 0))
        tree.bind("<<TreeviewSelect>>", lambda _event: self._order_selected())
        if tree.get_children():
            tree.selection_set(tree.get_children()[0])
            self._order_selected()

    def _selected_order(self):
        codes = self.order_tree.selection()
        if not codes:
            raise ValueError("Select an order in the list first.")
        return codes[0]

    def _order_selected(self):
        def render():
            order = self.service.order(self._selected_order())
            if not order:
                return
            grouped = {}
            for item in order["items"]:
                grouped.setdefault((item["stall_id"], item["stall_name"]), []).append(item)
            self.ticket_keys = list(grouped)
            labels = [f"Stall {s[0]:02d} · {s[1]}" for s in self.ticket_keys]
            self.stall_ticket_combo["values"] = labels
            if labels:
                self.stall_ticket_var.set(labels[0])
            notes = [f"{order['code']} | {order['status']} | {order['fulfillment']}",
                     f"Member: {order['member_id'] or 'Guest'}  |  Payment: {order['payment_status']}", ""]
            for (stall_id, name), items in grouped.items():
                notes.append(f"STALL {stall_id:02d}  ·  {name}")
                notes += [f"    {item['quantity']} × {item['item_name']}   [{item['kitchen_status']}]" for item in items]
            self.order_details.delete("1.0", "end")
            self.order_details.insert("1.0", "\n".join(notes))
        safe_action(render)

    def _confirm_payment(self):
        code = self._selected_order()
        self.service.confirm_demo_payment(code)
        self.show_page("Order operations")

    def _ready_stall(self):
        code = self._selected_order()
        index = self.stall_ticket_combo.current()
        if index < 0:
            raise ValueError("Select the stall whose food is ready.")
        self.service.stall_ready(code, self.ticket_keys[index][0])
        self.show_page("Order operations")

    def _complete(self):
        code = self._selected_order()
        points = self.service.fulfill_order(code)
        messagebox.showinfo("Order complete", f"{code} completed.\nPreviously earned at payment: {points} points")
        self.show_page("Order operations")

    def _cancel(self):
        code = self._selected_order()
        self.service.cancel_unpaid_order(code)
        self.show_page("Order operations")

    def page_members(self, parent):
        self.title_block(parent, "Members & community rewards", "Membership card → earn points → exchange points for a voucher → apply voucher during checkout.")
        row = tk.Frame(parent, bg=BG)
        row.pack(fill="both", expand=True)
        register = self.card(row, width=355)
        register.pack(side="left", fill="y", padx=(0, 14))
        register.pack_propagate(False)
        self.label(register, "REGISTER A MEMBER", 13, NAVY, True).pack(anchor="w", pady=(0, 14))
        self.label(register, "Member display name", 9, MUTED, True).pack(anchor="w")
        self.new_member_name = tk.StringVar()
        self.entry(register, self.new_member_name).pack(fill="x", ipady=10, pady=(7, 11))
        self.button(register, "Create member card", lambda: safe_action(self._register_member),
                    primary=True).pack(fill="x")
        tk.Frame(register, bg=LINE, height=1).pack(fill="x", pady=21)
        self.label(register, "LOOK UP MEMBER", 13, NAVY, True).pack(anchor="w", pady=(0, 10))
        self.member_search = tk.StringVar(value=self.member_var.get())
        self.entry(register, self.member_search).pack(fill="x", ipady=10)
        self.button(register, "Show member & rewards", lambda: safe_action(self._show_member),
                    small=True).pack(fill="x", pady=(11, 8))
        self.label(register, "The card QR contains only the membership ID. It is not a login credential.",
                   9, MUTED, wraplength=315, justify="left").pack(anchor="w", pady=12)
        details = self.card(row)
        details.pack(side="left", fill="both", expand=True)
        self.member_details = details
        self.label(details, "MEMBER DETAILS", 13, NAVY, True).pack(anchor="w")
        self.label(details, "Create a member or enter an existing ID to see points, vouchers and export their demonstration card.",
                   11, MUTED, wraplength=590, justify="left").pack(anchor="w", pady=16)

    def _register_member(self):
        member_id = self.service.register_member(self.new_member_name.get())
        self.member_search.set(member_id)
        self.member_var.set(member_id)
        self._show_member()
        messagebox.showinfo("Member registered", f"New member ID: {member_id}\nUse this ID at checkout.")

    def _show_member(self):
        member_id = self.member_search.get().strip().upper()
        info = self.service.member(member_id)
        if not info:
            raise ValueError("Member ID was not found. Example: SC123456")
        self.member_var.set(member_id)
        for child in self.member_details.winfo_children():
            child.destroy()
        self.label(self.member_details, "COMMUNITY MEMBER", 10, TEAL, True).pack(anchor="w")
        self.label(self.member_details, info["name"], 23, NAVY, True).pack(anchor="w", pady=(6, 0))
        self.label(self.member_details, info["id"], 16, MUTED, True).pack(anchor="w", pady=(3, 14))
        self.label(self.member_details, str(info["points"]), 32, TEAL, True).pack(anchor="w")
        self.label(self.member_details, "AVAILABLE LOYALTY POINTS", 9, MUTED, True).pack(anchor="w")
        self.button(self.member_details, "Export member card PNG",
                    lambda m=info: safe_action(lambda: self._export_card(m)), small=True).pack(anchor="w", pady=(16, 19))
        self.label(self.member_details, "REDEEM POINTS FOR A VOUCHER", 11, NAVY, True).pack(anchor="w", pady=(0, 10))
        rewards = tk.Frame(self.member_details, bg=WHITE)
        rewards.pack(anchor="w")
        for cost, amount in VOUCHER_TIERS.items():
            self.button(rewards, f"{cost} pts → {money(amount)}",
                        lambda c=cost, mid=member_id: safe_action(lambda: self._redeem(mid, c)),
                        small=True).pack(side="left", padx=(0, 9))
        self.label(self.member_details, "VOUCHER HISTORY", 10, NAVY, True).pack(anchor="w", pady=(26, 8))
        vouchers = self.service.vouchers(member_id)
        if not vouchers:
            self.label(self.member_details, "No vouchers yet.", 10, MUTED).pack(anchor="w")
        for v in vouchers[:8]:
            self.label(self.member_details,
                       f"{v['code']}  •  {money(v['amount_cents'])}  •  {'USED' if v['used_order_id'] else 'AVAILABLE'}",
                       10, DARK).pack(anchor="w", pady=4)

    def _redeem(self, member_id, tier):
        code = self.service.redeem_points(member_id, tier)
        self.member_search.set(member_id)
        self._show_member()
        messagebox.showinfo("Voucher created", f"Voucher code: {code}\nEnter it at checkout with the same member ID.")

    def _export_card(self, member):
        path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG image", "*.png")],
                                            initialfile=f"member_{member['id']}.png")
        if path:
            export_member_card(member, path)
            messagebox.showinfo("Member card saved", f"Saved member card:\n{path}")

    def page_manager(self, parent):
        self.title_block(parent, "Stall & menu manager", "The 25 stalls share one catalogue, but prices, stock and availability belong to each stall.")
        layout = self.card(parent, padding=15)
        layout.pack(fill="both", expand=True)
        top = tk.Frame(layout, bg=WHITE)
        top.pack(fill="x", pady=(0, 12))
        self.label(top, "Select stall", 10, MUTED, True).pack(side="left", padx=(0, 11))
        self.manager_stalls = self.service.stalls()
        self.manager_stall_var = tk.StringVar(value=f"01 - {self.manager_stalls[0]['name']}")
        box = ttk.Combobox(top, state="readonly", textvariable=self.manager_stall_var,
                           width=44, values=[f"{s['id']:02d} - {s['name']}" for s in self.manager_stalls])
        box.pack(side="left", padx=(0, 14))
        self.button(top, "Show this menu", self._load_manager, small=True).pack(side="left")
        cols = ("id", "name", "price", "stock", "status")
        tree = ttk.Treeview(layout, columns=cols, show="headings", height=13)
        for c, width in zip(cols, (65, 410, 130, 90, 115)):
            tree.heading(c, text=c.upper())
            tree.column(c, width=width, minwidth=65, stretch=True)
        tree.pack(fill="both", expand=True)
        self.manager_tree = tree
        tree.bind("<<TreeviewSelect>>", lambda _event: self._manager_selected())
        panel = tk.Frame(layout, bg=WHITE)
        panel.pack(fill="x", pady=(17, 0))
        self.edit_price = tk.StringVar()
        self.edit_stock = tk.StringVar()
        self.edit_available = tk.BooleanVar(value=True)
        for label, var, width in [("Selling price (RM)", self.edit_price, 15),
                                  ("Remaining stock", self.edit_stock, 13)]:
            part = tk.Frame(panel, bg=WHITE)
            part.pack(side="left", padx=(0, 17))
            self.label(part, label, 9, MUTED, True).pack(anchor="w", pady=(0, 5))
            self.entry(part, var, width).pack(ipady=9)
        tk.Checkbutton(panel, text="Available", variable=self.edit_available,
                       bg=WHITE, fg=DARK, font=(FONT, 10)).pack(side="left", padx=5)
        self.button(panel, "Save selected dish", lambda: safe_action(self._save_manager),
                    primary=True).pack(side="right")
        self._load_manager()

    def _load_manager(self):
        text = self.manager_stall_var.get()
        self._editing_stall = int(text.split(" ", 1)[0])
        for r in self.manager_tree.get_children():
            self.manager_tree.delete(r)
        for item in self.service.items(stall_id=self._editing_stall):
            self.manager_tree.insert("", "end", iid=str(item["id"]), values=(
                item["id"], item["name"], money(item["price_cents"]), item["stock"],
                "Available" if item["available"] else "Hidden"))

    def _manager_selected(self):
        selection = self.manager_tree.selection()
        if not selection:
            return
        item_id = int(selection[0])
        info = next((item for item in self.service.items(stall_id=self._editing_stall) if item["id"] == item_id), None)
        if info:
            self.edit_price.set(f"{info['price_cents'] / 100:.2f}")
            self.edit_stock.set(str(info["stock"]))
            self.edit_available.set(bool(info["available"]))

    def _save_manager(self):
        selection = self.manager_tree.selection()
        if not selection:
            raise ValueError("Select a menu item first.")
        try:
            price = int(round(float(self.edit_price.get()) * 100))
            stock = int(self.edit_stock.get())
        except ValueError:
            raise ValueError("Enter a number for price and a whole number for stock.") from None
        self.service.update_item(int(selection[0]), price, stock, self.edit_available.get())
        self._load_manager()
        messagebox.showinfo("Item updated", "Selling price, stock and availability saved to the shared database.")

    def page_reports(self, parent):
        self.title_block(parent, "Sales & records", "Real-time reports from completed orders, with a CSV export and printable PDF receipt.")
        stats = self.service.summary()
        cards = tk.Frame(parent, bg=BG)
        cards.pack(fill="x", pady=(0, 17))
        for i, (label, figure) in enumerate([
            ("ALL ORDERS", str(stats["orders"])), ("AWAITING PAYMENT", str(stats["pending"])),
            ("COMPLETED SALES", money(stats["completed_sales_cents"])), ("MEMBERS", str(stats["members"])),
        ]):
            frame = self.card(cards, padding=14)
            frame.grid(row=0, column=i, sticky="nsew", padx=(0, 9) if i < 3 else 0)
            cards.columnconfigure(i, weight=1)
            self.label(frame, figure, 18, NAVY, True).pack(anchor="w")
            self.label(frame, label, 9, MUTED, True).pack(anchor="w", pady=6)
        panel = self.card(parent, padding=15)
        panel.pack(fill="both", expand=True)
        self.label(panel, "Sales by stall (completed orders only)", 12, NAVY, True).pack(anchor="w", pady=(0, 10))
        cols = ("stall", "category", "units", "gross")
        tree = ttk.Treeview(panel, columns=cols, show="headings", height=12)
        for c, width in zip(cols, (450, 140, 90, 170)):
            tree.heading(c, text=c.upper())
            tree.column(c, width=width, stretch=True)
        tree.pack(fill="both", expand=True)
        for row in self.service.sales_by_stall():
            tree.insert("", "end", values=(row["name"], row["category"], row["units"],
                                                   money(row["gross_cents"])))
        actions = tk.Frame(panel, bg=WHITE)
        actions.pack(fill="x", pady=(14, 0))
        self.button(actions, "Export orders CSV", lambda: safe_action(self._export_csv),
                    primary=True, small=True).pack(side="left", padx=(0, 9))
        self.button(actions, "Refresh report", lambda: self.show_page("Sales reports"), small=True).pack(side="left")
        self.report_order_code = tk.StringVar()
        self.label(actions, "Receipt order code:", 9, MUTED, True).pack(side="left", padx=(35, 9))
        self.entry(actions, self.report_order_code, width=14).pack(side="left", ipady=8)
        self.button(actions, "Save receipt PDF", lambda: safe_action(self._export_receipt), small=True).pack(side="left", padx=9)

    def _export_csv(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")],
                                            initialfile="samarahan_orders.csv")
        if path:
            count = self.service.export_orders_csv(path)
            messagebox.showinfo("CSV saved", f"Exported {count} order records to:\n{path}")

    def _export_receipt(self):
        order = self.service.order(self.report_order_code.get())
        if not order:
            raise ValueError("Enter an existing order code such as SH-000001.")
        path = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF", "*.pdf")],
                                            initialfile=f"receipt_{order['code']}.pdf")
        if path:
            export_receipt_pdf(order, path)
            messagebox.showinfo("Receipt saved", f"PDF receipt written to:\n{path}")

    def page_mobile(self, parent):
        self.title_block(parent, "QR self-ordering", "Generate a table-specific QR that opens a mobile ordering website on the same local Wi-Fi.")
        wrap = tk.Frame(parent, bg=BG)
        wrap.pack(fill="both", expand=True)
        left = self.card(wrap, width=490)
        left.pack(side="left", fill="both", expand=True, padx=(0, 15))
        self.label(left, "MOBILE ORDERING SERVER", 14, NAVY, True).pack(anchor="w", pady=(0, 14))
        self.label(left, "1. Connect laptop and phone to the same Wi-Fi.\n2. Start the local server.\n3. Set a table number (or select pickup).\n4. Show the QR and scan it on your phone.",
                   11, DARK, justify="left", wraplength=480).pack(anchor="w", pady=(0, 18))
        row = tk.Frame(left, bg=WHITE)
        row.pack(fill="x", pady=(0, 16))
        self.button(row, "Start QR ordering", lambda: safe_action(self._start_mobile),
                    primary=True, small=True).pack(side="left", padx=(0, 9))
        self.button(row, "Stop server", lambda: safe_action(self._stop_mobile), small=True).pack(side="left")
        self.label(left, "TABLE QR", 10, MUTED, True).pack(anchor="w")
        self.qr_table = tk.StringVar(value="1")
        self.entry(left, self.qr_table, width=8).pack(anchor="w", ipady=10, pady=(7, 12))
        self.button(left, "Update QR for this table", lambda: safe_action(self._refresh_qr), small=True).pack(anchor="w")
        self.mobile_url = tk.StringVar(value="Server not started yet")
        self.label(left, "LOCAL NETWORK URL", 9, MUTED, True).pack(anchor="w", pady=(22, 7))
        tk.Entry(left, textvariable=self.mobile_url, state="readonly", relief="flat", bd=0,
                 readonlybackground="#eef5f5", fg=NAVY, font=("Consolas", 9)).pack(fill="x", ipady=10)
        self.button(left, "Copy URL", self._copy_mobile_url, small=True).pack(anchor="w", pady=10)
        self.label(left, "SECURITY NOTE: This classroom demonstration has no login or HTTPS. Use only on a trusted local network, never expose the port publicly, and never enter real payment data.",
                   9, RED, wraplength=440, justify="left").pack(anchor="w", pady=13)
        right = self.card(wrap, width=360)
        right.pack(side="right", fill="both")
        self.label(right, "SCAN TO VIEW FOOD COURT MENU", 11, NAVY, True).pack(anchor="center", pady=(6, 18))
        self.qr_image_label = tk.Label(right, bg=WHITE)
        self.qr_image_label.pack(pady=8)
        self.label(right, "The QR is for ORDERING—not a real DuitNow payment code.",
                   10, MUTED, wraplength=300, justify="center").pack(anchor="center", pady=16)
        if self.mobile.httpd:
            self._refresh_qr()
        else:
            self.label(right, "Start the local server to generate the QR image.",
                       10, MUTED, wraplength=290).pack(anchor="center", pady=26)

    def _start_mobile(self):
        try:
            port = self.mobile.start(port=8765)
        except OSError:
            port = self.mobile.start(port=0)
        self.mobile_port = port
        self._refresh_qr()
        messagebox.showinfo("Mobile ordering started", "Ordering site is running on your laptop.\n"
                            "Keep Jupyter and this application open.\n"
                            "The same Wi-Fi network is required on your phone.")

    def _stop_mobile(self):
        self.mobile.stop()
        self.mobile_url.set("Server stopped")
        if hasattr(self, "qr_image_label"):
            self.qr_image_label.configure(image="", text="QR server stopped")
        self._qr_photo = None

    def _refresh_qr(self):
        if not self.mobile.httpd:
            raise ValueError("Start QR ordering first.")
        try:
            table = int(self.qr_table.get())
        except ValueError:
            raise ValueError("Enter table 1–80.") from None
        if not 1 <= table <= 80:
            raise ValueError("Enter table 1–80.")
        port = self.mobile.httpd.server_address[1]
        url = f"http://{local_ip()}:{port}/?table={table}"
        self.mobile_url.set(url)
        try:
            import qrcode
            from PIL import ImageTk
        except ImportError as exc:
            raise RuntimeError("QR preview needs pillow and qrcode. Install from requirements.txt") from exc
        picture = qrcode.make(url).convert("RGB").resize((270, 270))
        self._qr_photo = ImageTk.PhotoImage(picture)
        self.qr_image_label.configure(image=self._qr_photo, text="")

    def _copy_mobile_url(self):
        self.clipboard_clear()
        self.clipboard_append(self.mobile_url.get())
        self._notify("Mobile URL copied")

    def _close(self):
        try:
            self.mobile.stop()
        finally:
            self.destroy()

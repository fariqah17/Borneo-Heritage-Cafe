"""
Borneo Heritage Cafe - Visual GUI

Visual card interface extending CafeApp (VisualCafeApp IS-A CafeApp)
with PhotoLibrary integration, menu cards, and payment dialog.
"""

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox

from .gui import BG, MUTED, NAVY, RED, TEAL, WHITE, CafeApp, ScrollArea, safe_action
from .models import Currency, Customer, Fulfillment, InvalidOrderError


class PhotoLibrary:
    """Find and load menu photos from the assets folder."""
    def __init__(self, root):
        self.root = Path(root) / "photos"
        self.mapping = {}
        self._images = []

    def image(self, item, size=(160, 115)):
        """Return a Tk image when a matching asset exists; otherwise return None."""
        item_id = getattr(item, "item_id", getattr(item, "id", None))
        if item_id in self.mapping and self.mapping[item_id].exists():
            candidates = [self.mapping[item_id]]
        else:
            if not self.root.exists():
                return None
            name = getattr(item, "name", str(item)).lower().replace(" ", "_")
            candidates = [
                self.root / f"{name}.png",
                self.root / f"{name}.jpg",
                self.root / f"{name}.jpeg",
            ]

        try:
            from PIL import Image, ImageTk
        except ImportError:
            return None

        for path in candidates:
            if path.exists():
                picture = Image.open(path).convert("RGB")
                picture.thumbnail(size)
                photo = ImageTk.PhotoImage(picture)
                self._images.append(photo)
                return photo
        return None

    def replace(self, item_id, src):
        self.mapping[item_id] = Path(src)


class VisualCafeApp(CafeApp):
    """Visual card-based desktop GUI (UML: VisualCafeApp IS-A CafeApp)."""

    def __init__(self, db_path, asset_path):
        self.photos = PhotoLibrary(asset_path)
        self._current_items = []
        self._selected_mode = "Takeaway"
        super().__init__(db_path, asset_path, photos=self.photos)
        if hasattr(self.mobile, "photos") and self.mobile.photos is None:
            self.mobile.photos = self.photos
        self._refresh_menu_cards()
        self.show_page("Explore menu")

    def _refresh_menu_cards(self):
        """Reload available menu items from CafeService (UML: _refresh_menu_cards)."""
        self._current_items = self.service.get_available_menu()

    def page_explore(self, parent):
        """Render menu cards with photos, category filter, and search (UML: page_explore)."""
        self._refresh_menu_cards()
        self.title_block(
            parent,
            "Explore Borneo Heritage Menu",
            "Choose traditional Sarawak dishes and beverages. Add items to your order cart.",
        )

        strip = tk.Frame(parent, bg=BG)
        strip.pack(fill="x", pady=(0, 12))
        for cat in ("All", "Food", "Drink"):
            self.button(
                strip,
                cat,
                lambda c=cat: self._choose_category(c),
                primary=(self.category_var.get() == cat),
                small=True,
            ).pack(side="left", padx=(0, 8))

        total_qty = sum(line.quantity for line in self._order_lines())
        self.button(
            strip,
            f"VIEW CART  ({total_qty})",
            lambda: self.show_page("Cart & checkout"),
            primary=True,
            small=True,
        ).pack(side="right")

        search_bar = tk.Frame(parent, bg=BG)
        search_bar.pack(fill="x", pady=(0, 14))
        self.label(search_bar, "SEARCH MENU", 9, MUTED, True, BG).pack(
            side="left", padx=(0, 10)
        )
        field = self.entry(search_bar, self.search_var, width=36)
        field.pack(side="left", ipady=8, padx=(0, 8))
        self.button(search_bar, "Find", self._render_menu_cards, small=True).pack(
            side="left"
        )
        self.button(
            search_bar,
            "Upload item photo",
            lambda: safe_action(self._upload_photo_dialog),
            small=True,
        ).pack(side="right")

        self.menu_area = ScrollArea(parent, BG)
        self.menu_area.pack(fill="both", expand=True)
        self._render_menu_cards()

    def _choose_category(self, category):
        self.category_var.set(category)
        self.show_page("Explore menu")

    def _render_menu_cards(self):
        if not hasattr(self, "menu_area") or not self.menu_area.winfo_exists():
            return
        for child in self.menu_area.inner.winfo_children():
            child.destroy()

        term = self.search_var.get().strip().lower()
        cat = self.category_var.get()
        items = self._current_items

        if cat == "Food":
            items = [
                m
                for m in items
                if hasattr(m, "spice_level") or "Food" in type(m).name
            ]
        elif cat == "Drink":
            items = [
                m
                for m in items
                if hasattr(m, "is_iced") or "Drink" in type(m).name
            ]

        if term:
            items = [m for m in items if term in m.name.lower()]

        if not items:
            self.label(
                self.menu_area.inner,
                "No matching menu items found.",
                11,
                MUTED,
                bg=BG,
            ).pack(pady=30)
            return

        for index, item in enumerate(items):
            card = self.card(self.menu_area.inner, padding=14)
            card.grid(row=index // 3, column=index % 3, sticky="nsew", padx=6, pady=6)
            self.menu_area.inner.columnconfigure(index % 3, weight=1)

            is_drink = hasattr(item, "is_iced") or "Drink" in type(item).__name__
            hue = "#498a54" if is_drink else TEAL
            tk.Frame(card, bg=hue, height=4).pack(fill="x", pady=(0, 10))

            photo = self.photos.image(item, size=(180, 120))
            if photo:
                img_lbl = tk.Label(card, image=photo, bg=WHITE)
                img_lbl.image = photo
                img_lbl.pack(anchor="w", pady=(0, 8))

            tag_text = "BEVERAGE" if is_drink else "HERITAGE DISH"
            if hasattr(item, "spice_level"):
                tag_text += f"  •  Spice: {item.spice_level}"
            elif hasattr(item, "is_iced"):
                tag_text += f"  •  {'Iced' if item.is_iced else 'Hot'}"

            self.label(card, tag_text, 8, hue, True).pack(anchor="w")
            self.label(
                card, item.name, 12, NAVY, True, wraplength=240, justify="left"
            ).pack(anchor="w", pady=(5, 4))

            price_cents = getattr(
                item, "price_cents", item.get_price() if hasattr(item, "get_price") else 0
            )
            self.label(card, Currency.format(price_cents), 11, TEAL, True).pack(
                anchor="w"
            )

            stock = getattr(item, "stock", 0)
            self.label(card, f"Stock: {stock}", 9, MUTED).pack(
                anchor="w", pady=(2, 8)
            )

            if getattr(item, "available", True) and stock > 0:
                self.button(
                    card,
                    "+ Add to order",
                    lambda m=item: safe_action(lambda: self._add_to_cart(m)),
                    primary=True,
                    small=True,
                ).pack(anchor="w")
            else:
                self.label(card, "SOLD OUT", 9, RED, True).pack(anchor="w")

    def _add_to_cart(self, item):
        if self.current_customer is None:
            self.current_customer = Customer.create_customer(
                self.customer_name_var.get().strip() or "Guest",
                self.customer_phone_var.get().strip() or "0000000000",
            )
        if self.cart is None:
            self.cart = self.service.cafe.place_order(self.current_customer)

        self.cart.add_item(item, 1)
        self._notify(f"Added {item.name} to order")
        self.show_page("Explore menu")

    def _upload_photo_dialog(self):
        if not self._current_items:
            raise ValueError("No menu items available.")
        path = filedialog.askopenfilename(
            filetypes=[("Image files", "*.png *.jpg *.jpeg")]
        )
        if not path:
            return
        first = self._current_items[0]
        item_id = getattr(first, "item_id", first.name)
        self.photos.replace(item_id, path)
        self._render_menu_cards()

    def _payment_dialog(self):
        """Process order placement and simulated payment."""

        if self.cart is None or not self._order_lines():
            raise InvalidOrderError("Your cart is empty.")

        name = self.customer_name_var.get().strip() or "Guest"
        phone = self.customer_phone_var.get().strip() or "0000000000"

        if self.current_customer is None:
            self.current_customer = Customer.create_customer(name, phone)
        else:
            self.current_customer.name = name
            self.current_customer.phone = phone

        self._selected_mode = self.fulfillment_var.get()

        table_str = self.table_var.get().strip()
        table_num = int(table_str) if table_str.isdigit() else None

        fulfillment = Fulfillment(
            mode=self._selected_mode,
            table_number=table_num
        )

        if hasattr(self.cart, "fulfillment"):
            self.cart.fulfillment = fulfillment

        total = self.cart.calculate_total() + fulfillment.delivery_fee()
        method = self.payment_var.get()

        self.service.place_order(
            self.current_customer,
            self.cart,
            fulfillment
        )

        if method == "QR Pay":
            self._qr_payment_popup(total)
            return

        instructions = self.service.process_payment(
            self.cart, method, total
        )

        self._finish_payment(total, instructions)


    def _finish_payment(self, total, instructions):
        oid = self._order_id()

        messagebox.showinfo(
            "Order confirmed",
            f"Order #{oid} confirmed!\n\n"
            f"Customer: {self.current_customer.name}\n"
            f"Mode: {self._selected_mode}\n"
            f"Total: {Currency.format(total)}\n\n"
            f"{instructions}",
        )

        self.cart = None
        self._refresh_menu_cards()
        self.show_page("Order operations")

    def _qr_payment_popup(self, total):
        """Display a scannable demo QR code."""

        import qrcode
        from PIL import ImageTk

        oid = self._order_id()

        popup = tk.Toplevel(self)
        popup.title("QR Demo Payment")
        popup.geometry("420x570")
        popup.configure(bg=BG)
        popup.transient(self)
        popup.grab_set()

        tk.Label(popup, text="BORNEO HERITAGE CAFE", font=("Arial", 16, "bold"), bg=BG, fg=TEAL).pack(pady=(20, 5))
        tk.Label(popup, text=f"ORDER #{oid}", font=("Arial", 11, "bold"), bg=BG, fg=NAVY).pack(pady=5)
        tk.Label(popup, text=Currency.format(total), font=("Arial", 23, "bold"), bg=BG, fg=TEAL).pack(pady=10)
        demo_data = (
            f"BORNEO HERITAGE CAFE DEMO PAYMENT | "
            f"ORDER {oid} | AMOUNT {Currency.format(total)} | "
            f"NOT A REAL PAYMENT"
        )

        qr = qrcode.QRCode(version=1, box_size=8, border=4)
        qr.add_data(demo_data)
        qr.make(fit=True)

        qr_image = qr.make_image(fill_color="black", back_color="white").convert("RGB")
        qr_photo = ImageTk.PhotoImage(qr_image)

        image_label = tk.Label(popup, image=qr_photo, bg=BG)
        image_label.image = qr_photo
        image_label.pack(pady=10)

        tk.Label(popup, text="DEMO QR ONLY - NOT BANK PAYMENT", font=("Arial", 9, "bold"), bg=BG, fg=RED).pack(pady=5)

        def confirm_payment():
            instructions = self.service.process_payment(self.cart, "QR Pay", total)
            popup.destroy()
            self._finish_payment(total, instructions)

        def leave_unpaid():
            popup.destroy()
            messagebox.showinfo("Order saved", f"Order #{oid} saved.\n" "Payment status: Awaiting Payment.\n" "Please pay at the cashier.")
            self.cart = None
            self._refresh_menu_cards()
            self.show_page("Order operations")

        confirm_btn = tk.Button(popup, text="CONFIRM DEMO PAYMENT", command=confirm_payment, bg=TEAL, fg=WHITE, font=("Arial", 10, "bold"), padx=12, pady=10)
        confirm_btn.pack(fill="x", padx=35, pady=(12, 6))
        cashier_btn = tk.Button(popup, text="LEAVE UNPAID / PAY AT CASHIER", command=leave_unpaid, bg=NAVY, fg=WHITE, font=("Arial", 9, "bold"), padx=12,
        pady=9)
        cashier_btn.pack(fill="x", padx=35, pady=5)
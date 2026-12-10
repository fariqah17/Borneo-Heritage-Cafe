"""Borneo Heritage Cafe menu catalogue.

The original file defines catalogue data first, followed by small helper
functions. This version keeps that approach but uses one cafe and the
existing Borneo CafeDatabase menu_items columns.
"""

# One cafe only.
CAFE = ("Borneo Heritage Cafe", "Sarawak traditional food")

# Menu entries: (name, price in sen, initial stock, available).
# Prices follow Member 1's menu. Stock 20 is a demo starting quantity.
MENU_ITEMS = [
    # FOOD - LAKSA SARAWAK
    ("Laksa Sarawak (Special)", 1500, 20, 1),
    ("Laksa Sarawak (Ayam)", 1200, 20, 1),
    ("Laksa Sarawak (Daging)", 1400, 20, 1),
    ("Laksa Sarawak (Seafood)", 1800, 20, 1),

    # FOOD - MEE KOLOK
    ("Mee Kolok (Ayam)", 900, 20, 1),
    ("Mee Kolok (Daging)", 1100, 20, 1),
    ("Mee Kolok (Kosong)", 600, 20, 1),

    # DRINKS
    ("Teh C Peng (Iced)", 400, 20, 1),
    ("Kopi O (Hot)", 300, 20, 1),
    ("Teh O Ais (Iced)", 350, 20, 1),
    ("Milo Ais (Iced)", 450, 20, 1),
]


def seed_cafe():
    """Return the single cafe record used by the Borneo Heritage Cafe system."""
    return CAFE


def seed_menu_items():
    """Return the cafe's initial menu entries."""
    return MENU_ITEMS


def seed_catalog(db, cafe_id=1):
    """Insert the initial menu when the cafe does not already have menu items.

    This follows the seed-on-empty approach used by the Pasar Sama project,
    adapted from stall_id to cafe_id and from multiple stalls to one cafe.
    """
    existing = db.query(
        "SELECT COUNT(*) AS total FROM menu_items WHERE cafe_id = ?",
        (cafe_id,),
    )
    if existing and existing[0]["total"] > 0:
        return 0

    with db.connect(write=True) as connection:
        connection.executemany(
            """
            INSERT INTO menu_items
                (cafe_id, name, price_cents, stock, available)
            VALUES (?, ?, ?, ?, ?)
            """,
            [
                (cafe_id, name, price_cents, stock, available)
                for name, price_cents, stock, available in seed_menu_items()
            ],
        )

    return len(MENU_ITEMS)


def get_catalog():
    """Return menu entries as dictionaries for GUI or service use."""
    return [
        {
            "name": name,
            "price_cents": price_cents,
            "stock": stock,
            "available": available,
        }
        for name, price_cents, stock, available in MENU_ITEMS
    ]
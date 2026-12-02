"""SQLite database layer: one shared system for 25 individual hawker stalls."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from .catalog import seed_stalls, menu_price_cents
from .access import DEFAULT_DEMO_PIN, make_pin

class HubDatabase:
    """Creates tables, seeds fictional stalls and offers safe SQL transactions."""
    def __init__(self, path):
        self.path = str(path)
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.setup()

    @contextmanager
    def connect(self, write=False):
        con = sqlite3.connect(self.path, timeout=15)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys = ON")
        con.execute("PRAGMA busy_timeout = 15000")
        try:
            if write:
                con.execute("BEGIN IMMEDIATE")
            yield con
            if write:
                con.commit()
        except Exception:
            if write:
                con.rollback()
            raise
        finally:
            con.close()

    def setup(self):
        with self.connect(write=True) as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS stalls (
                    id INTEGER PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL,
                    cuisine TEXT NOT NULL, enabled INTEGER NOT NULL DEFAULT 1
                );
                CREATE TABLE IF NOT EXISTS menu_items (
                    id INTEGER PRIMARY KEY, stall_id INTEGER NOT NULL REFERENCES stalls(id),
                    name TEXT NOT NULL, description TEXT NOT NULL, price_cents INTEGER NOT NULL,
                    stock INTEGER NOT NULL DEFAULT 80, available INTEGER NOT NULL DEFAULT 1
                );
                CREATE TABLE IF NOT EXISTS members (
                    id TEXT PRIMARY KEY, name TEXT NOT NULL,
                    points INTEGER NOT NULL DEFAULT 0, joined_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS vouchers (
                    code TEXT PRIMARY KEY, member_id TEXT NOT NULL REFERENCES members(id),
                    points_cost INTEGER NOT NULL, amount_cents INTEGER NOT NULL,
                    created_at TEXT NOT NULL, used_order_id INTEGER NULL
                );
                CREATE TABLE IF NOT EXISTS orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, code TEXT UNIQUE,
                    member_id TEXT NULL REFERENCES members(id),
                    fulfillment TEXT NOT NULL, table_number INTEGER NULL,
                    payment_method TEXT NOT NULL, payment_status TEXT NOT NULL,
                    status TEXT NOT NULL, subtotal_cents INTEGER NOT NULL,
                    delivery_fee_cents INTEGER NOT NULL, discount_cents INTEGER NOT NULL,
                    voucher_code TEXT NULL, total_cents INTEGER NOT NULL,
                    points_earned INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS order_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, order_id INTEGER NOT NULL REFERENCES orders(id),
                    stall_id INTEGER NOT NULL REFERENCES stalls(id),
                    menu_item_id INTEGER NOT NULL REFERENCES menu_items(id),
                    item_name TEXT NOT NULL, unit_price_cents INTEGER NOT NULL,
                    quantity INTEGER NOT NULL, kitchen_status TEXT NOT NULL DEFAULT 'WAITING'
                );
                CREATE TABLE IF NOT EXISTS payment_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, order_id INTEGER NOT NULL REFERENCES orders(id),
                    event_name TEXT NOT NULL, description TEXT NOT NULL, created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS points_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, member_id TEXT NOT NULL REFERENCES members(id),
                    order_id INTEGER NULL, delta INTEGER NOT NULL, note TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_items_stall ON menu_items(stall_id);
                CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status);
                CREATE INDEX IF NOT EXISTS idx_vouchers_member ON vouchers(member_id);
            """)
            # Backward-compatible schema changes for projects already opened once.
            for table, name, declaration in [
                ('menu_items', 'kind', "TEXT NOT NULL DEFAULT 'Food'"),
                ('members', 'total_spent_cents', 'INTEGER NOT NULL DEFAULT 0'),
                ('vouchers', 'free_drink', 'INTEGER NOT NULL DEFAULT 0'),
                ('orders', 'free_drink_discount_cents', 'INTEGER NOT NULL DEFAULT 0'),
            ]:
                existing={row['name'] for row in db.execute(f'PRAGMA table_info({table})')}
                if name not in existing:
                    db.execute(f'ALTER TABLE {table} ADD COLUMN {name} {declaration}')
                    if table=='menu_items' and name=='kind':
                        db.execute("UPDATE menu_items SET kind='Drink' WHERE stall_id IN (11,12)")
            db.execute("CREATE TABLE IF NOT EXISTS stall_pins (stall_id INTEGER PRIMARY KEY, salt TEXT NOT NULL, pin_hash TEXT NOT NULL)")
            # 0=management. Each stall can later set its own PIN.
            for stall_id in range(26):
                if not db.execute('SELECT 1 FROM stall_pins WHERE stall_id=?',(stall_id,)).fetchone():
                    salt, pin_hash = make_pin(DEFAULT_DEMO_PIN)
                    db.execute('INSERT INTO stall_pins(stall_id,salt,pin_hash) VALUES (?,?,?)',
                               (stall_id,salt,pin_hash))
            if db.execute("SELECT COUNT(*) AS n FROM stalls").fetchone()["n"] == 0:
                for i, (name, category, cuisine, names) in enumerate(seed_stalls(), 1):
                    db.execute("INSERT INTO stalls(id,name,category,cuisine) VALUES (?,?,?,?)", (i,name,category,cuisine))
                    for j, menu_name in enumerate(names):
                        db.execute("INSERT INTO menu_items(stall_id,name,description,price_cents,stock,kind) VALUES (?,?,?,?,?,?)",
                                   (i, menu_name, f"Made to order at {name}. Example price; edit for your group project.", menu_price_cents(i-1,j), 80, 'Drink' if i in (11,12) else 'Food'))

    def query(self, sql, args=()):
        with self.connect() as db:
            return [dict(r) for r in db.execute(sql,args).fetchall()]

    def one(self, sql, args=()):
        with self.connect() as db:
            r=db.execute(sql,args).fetchone()
            return dict(r) if r else None

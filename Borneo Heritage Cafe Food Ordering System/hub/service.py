"""Core business rules: multi-stall orders, pickup/delivery, vouchers, queues.

CURRENCY: all currency values use integer sen. No actual payments or certification.
"""
import csv
import secrets
from .access import StaffSessions, make_pin, pin_matches
from datetime import datetime
from pathlib import Path
from .database import HubDatabase
from .models import (
    ValidationError, AvailabilityError, LoyaltyError, PAYMENT_OPTIONS,
    PAYMENT_DIRECTORY, Basket, MenuItem, Fulfillment, Member, Stall
)

VOUCHER_TIERS = {100: 1000, 200: 2000, 500: 5000, 1000: 10000}  # points => RM10/20/50/100 in sen
# 100-point tier additionally grants one free drink when a drink is ordered.
DELIVERY_FEE_CENTS = 200
MAX_TABLE_NUMBER = 80

def timestamp():
    return datetime.now().strftime('%Y-%m-%d %H:%M:%S')

class HawkerService:
    """Connects database records to ordering, member points and stall workflows."""
    def __init__(self, db_path):
        self.db = HubDatabase(db_path)
        self.staff_sessions = StaffSessions()

    def stalls(self, category="All"):
        if category == "All":
            rows = self.db.query("SELECT * FROM stalls WHERE enabled=1 ORDER BY id")
            return [self._stall_record(row) for row in rows]
        rows = self.db.query("SELECT * FROM stalls WHERE enabled=1 AND category=? ORDER BY id", (category,))
        return [self._stall_record(row) for row in rows]

    @staticmethod
    def _stall_record(row):
        stall = Stall(row["id"], row["name"], row["category"], row["cuisine"])
        return {**row, "display_name": stall.display_name()}

    def items(self, stall_id=None, query=""):
        sql = "SELECT m.*,s.name AS stall_name,s.category AS stall_category FROM menu_items m JOIN stalls s ON s.id=m.stall_id WHERE s.enabled=1"
        args = []
        if stall_id:
            sql += " AND s.id=?"; args.append(int(stall_id))
        if query.strip():
            sql += " AND (m.name LIKE ? OR s.name LIKE ?)"
            args += [f"%{query.strip()}%"]*2
        sql += " ORDER BY s.id,m.id"
        rows = self.db.query(sql, args)
        for row in rows:
            menu_item = MenuItem.from_row(row)
            row["price_display"] = menu_item.price_cents / 100
        return rows

    def authenticate_stall(self, stall_id, pin):
        """Unlock only the requested stall's own menu."""
        stall_id=int(stall_id)
        if not self.db.one('SELECT 1 FROM stalls WHERE id=?',(stall_id,)):
            raise ValidationError('Stall not found.')
        return self._authenticate(stall_id, pin)

    def authenticate_management(self, pin):
        """Management may edit every stall; intentionally local demonstration only."""
        return self._authenticate(0,pin)

    def _authenticate(self, stall_id, pin):
        record=self.db.one('SELECT * FROM stall_pins WHERE stall_id=?',(stall_id,))
        if not record or not pin_matches(pin,record):
            raise ValidationError('Incorrect staff PIN for this stall.')
        return self.staff_sessions.grant(stall_id)

    def require_stall_access(self, stall_id, token):
        return self.staff_sessions.require(token,stall_id)

    def staff_scope(self, token):
        return self.staff_sessions.scope(token)

    def lock_staff(self,token):
        self.staff_sessions.revoke(token)

    def change_staff_pin(self, stall_id, new_pin, token):
        self.require_stall_access(stall_id,token)
        salt,hashed=make_pin(new_pin)
        with self.db.connect(write=True) as db:
            db.execute('UPDATE stall_pins SET salt=?, pin_hash=? WHERE stall_id=?',
                       (salt,hashed,int(stall_id)))

    def update_item(self, item_id, price_cents, stock, available, token=None,
                    name=None, description=None, kind=None):
        """Edit the selected item only after verifying its stall ownership."""
        if isinstance(price_cents,bool) or not isinstance(price_cents,int) or not 50<=price_cents<=100000:
            raise ValidationError('Price must be RM0.50–RM1000.00.')
        if isinstance(stock,bool) or not isinstance(stock,int) or not 0<=stock<=100000:
            raise ValidationError('Stock must be an integer between 0 and 100000.')
        with self.db.connect(write=True) as db:
            original=db.execute('SELECT * FROM menu_items WHERE id=?',(item_id,)).fetchone()
            if not original:raise ValidationError('Menu item was not found.')
            self.require_stall_access(original['stall_id'],token)
            name = str(original['name'] if name is None else name).strip()
            description = str(original['description'] if description is None else description).strip()
            kind = original['kind'] if kind is None else kind
            if not 2 <= len(name) <= 90:raise ValidationError('Menu name must be 2–90 characters.')
            if len(description)>250:raise ValidationError('Description must be 250 characters or less.')
            if kind not in ('Food','Drink'):raise ValidationError('Choose Food or Drink.')
            db.execute("""UPDATE menu_items SET name=?,description=?,kind=?,price_cents=?,stock=?,available=?
                       WHERE id=?""",(name,description,kind,price_cents,stock,int(bool(available)),item_id))

    def add_menu_item(self, stall_id, name, description, kind, price_cents, stock, token):
        """Create a new menu choice in an authorized stall."""
        stall_id=int(stall_id)
        self.require_stall_access(stall_id,token)
        name=str(name).strip();description=str(description).strip()
        if not 2<=len(name)<=90:raise ValidationError('Name must be 2–90 characters.')
        if len(description)>250:raise ValidationError('Description is too long.')
        if kind not in ('Food','Drink'):raise ValidationError('Choose Food or Drink.')
        if not isinstance(price_cents,int) or not 50<=price_cents<=100000:
            raise ValidationError('Price must be RM0.50–RM1000.00.')
        if not isinstance(stock,int) or not 0<=stock<=100000:
            raise ValidationError('Stock must be 0–100000.')
        with self.db.connect(write=True) as db:
            if not db.execute('SELECT 1 FROM stalls WHERE id=?',(stall_id,)).fetchone():
                raise ValidationError('Stall not found.')
            cur=db.execute("""INSERT INTO menu_items
                    (stall_id,name,description,kind,price_cents,stock,available)
                    VALUES (?,?,?,?,?,?,1)""",(stall_id,name,description,kind,price_cents,stock))
            return cur.lastrowid

    def register_member(self, name):
        name=str(name).strip()
        if not 2<=len(name)<=70:
            raise ValidationError("Member name must be 2–70 characters.")
        with self.db.connect(write=True) as db:
            for _ in range(20):
                member_id="SC"+''.join(str(secrets.randbelow(10)) for _ in range(6))
                if not db.execute("SELECT 1 FROM members WHERE id=?",(member_id,)).fetchone(): break
            else: raise ValidationError("Could not generate a unique member ID.")
            db.execute("INSERT INTO members(id,name,points,joined_at) VALUES (?,?,0,?)",(member_id,name,timestamp()))
            return member_id

    def member(self, member_id):
        return self.db.one("SELECT * FROM members WHERE id=?",(str(member_id).strip().upper(),))

    def members(self):
        return self.db.query("SELECT * FROM members ORDER BY joined_at DESC LIMIT 300")

    def vouchers(self, member_id):
        return self.db.query("SELECT * FROM vouchers WHERE member_id=? ORDER BY created_at DESC",(member_id.strip().upper(),))

    def redeem_points(self, member_id, tier_points):
        member_id=str(member_id).strip().upper()
        tier_points=int(tier_points)
        if tier_points not in VOUCHER_TIERS:
            raise LoyaltyError("Choose 100, 200, 500 or 1000 points.")
        with self.db.connect(write=True) as db:
            user=db.execute("SELECT * FROM members WHERE id=?",(member_id,)).fetchone()
            if not user: raise LoyaltyError("Member ID not found.")
            member = Member(user['id'], user['name'], user['points'])
            if not member.can_redeem(tier_points):
                raise LoyaltyError(f"Requires {tier_points} points; member has {member.points}.")
            code="SV-"+secrets.token_hex(4).upper()
            db.execute("UPDATE members SET points=points-? WHERE id=?",(tier_points,member_id))
            db.execute("INSERT INTO vouchers(code,member_id,points_cost,amount_cents,created_at,free_drink) VALUES (?,?,?,?,?,?)",
                       (code,member_id,tier_points,VOUCHER_TIERS[tier_points],timestamp(),1 if tier_points==100 else 0))
            db.execute("INSERT INTO points_events(member_id,order_id,delta,note,created_at) VALUES (?,?,?,?,?)",
                       (member_id,None,-tier_points,f"Voucher {code}",timestamp()))
            return code

    def place_order(self, choices, fulfillment, table_number, payment_method, member_id="", voucher_code=""):
        """Reserve menu stock atomically and create a multi-stall order.

        choices: [{"item_id": integer, "qty": integer}, ...] from desktop or phone.
        All payment options remain awaiting cashier confirmation.
        """
        if not isinstance(choices,list) or not 1<=len(choices)<=60:
            raise ValidationError("Choose 1–60 menu lines.")
        delivery_choice = Fulfillment(fulfillment, table_number)
        table_number = delivery_choice.table_number
        if payment_method not in PAYMENT_OPTIONS:
            raise ValidationError("Choose one available demo payment method.")
        member_id=(str(member_id).strip().upper() or None)
        voucher_code=str(voucher_code).strip().upper() or None
        merged={}
        for choice in choices:
            if not isinstance(choice,dict): raise ValidationError("Invalid menu line.")
            try:
                item_id=int(choice["item_id"])
                qty=int(choice["qty"])
            except (ValueError,TypeError,KeyError):
                raise ValidationError("Item IDs and quantities must be whole numbers.") from None
            if not 1<=qty<=20 or not 1<=item_id<=10000000:
                raise ValidationError("Quantities must be 1–20 per line.")
            merged[item_id]=merged.get(item_id,0)+qty
        if len(merged)>40 or any(q>20 for q in merged.values()):
            raise ValidationError("At most 40 different items; at most 20 per item.")
        with self.db.connect(write=True) as db:
            if member_id and not db.execute("SELECT 1 FROM members WHERE id=?",(member_id,)).fetchone():
                raise LoyaltyError("Member ID not found. Clear it or register first.")
            fetched=[]
            basket = Basket()
            for item_id,qty in merged.items():
                item=db.execute("SELECT * FROM menu_items WHERE id=?",(item_id,)).fetchone()
                if item is None or not item['available']:
                    raise AvailabilityError(f"Item #{item_id} is not available.")
                if item['stock']<qty: raise AvailabilityError(f"Only {item['stock']} left for {item['name']}.")
                if not db.execute("SELECT enabled FROM stalls WHERE id=?",(item['stall_id'],)).fetchone()['enabled']:
                    raise AvailabilityError("Selected stall is closed.")
                menu_item = MenuItem.from_row(item)
                basket.add(menu_item, qty)
                fetched.append((item, qty))
            subtotal = basket.subtotal()
            if subtotal > 2000000: raise ValidationError("Order exceeds the demonstration limit.")
            delivery = delivery_choice.delivery_fee()
            discount=0
            free_drink_discount=0
            if voucher_code:
                if not member_id: raise LoyaltyError("Enter the voucher owner's member ID.")
                v=db.execute("SELECT * FROM vouchers WHERE code=?",(voucher_code,)).fetchone()
                if not v or v['member_id']!=member_id or v['used_order_id'] is not None:
                    raise LoyaltyError("Voucher is not valid or has already been used.")
                discount=min(v['amount_cents'],subtotal)
                if v['free_drink']:
                    # RM10 reward includes the least expensive single eligible drink.
                    drink_prices=[item['price_cents'] for item,qty in fetched if item['kind']=='Drink' and qty>0]
                    if drink_prices:
                        free_drink_discount=min(min(drink_prices),max(0,subtotal-discount))
                        discount+=free_drink_discount
            total=subtotal+delivery-discount
            now=timestamp()
            cur=db.execute("INSERT INTO orders(code,member_id,fulfillment,table_number,payment_method,payment_status,status,subtotal_cents,delivery_fee_cents,discount_cents,voucher_code,total_cents,created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (None,member_id,fulfillment,table_number,payment_method,'AWAITING_CONFIRMATION','AWAITING_PAYMENT',subtotal,delivery,discount,voucher_code,total,now))
            order_id=cur.lastrowid
            order_code=f"SH-{order_id:06d}"
            db.execute("UPDATE orders SET code=?,free_drink_discount_cents=? WHERE id=?",(order_code,free_drink_discount,order_id))
            if voucher_code:
                db.execute("UPDATE vouchers SET used_order_id=? WHERE code=?",(order_id,voucher_code))
            for item,qty in fetched:
                db.execute("UPDATE menu_items SET stock=stock-? WHERE id=?",(qty,item['id']))
                db.execute("INSERT INTO order_items(order_id,stall_id,menu_item_id,item_name,unit_price_cents,quantity,kitchen_status) VALUES (?,?,?,?,?,?,'WAITING')",
                           (order_id,item['stall_id'],item['id'],item['name'],item['price_cents'],qty))
            db.execute("INSERT INTO payment_events(order_id,event_name,description,created_at) VALUES (?,?,?,?)",
                       (order_id,'ORDER_PLACED',PAYMENT_DIRECTORY.guidance(payment_method),now))
            return order_code

    def orders(self, limit=150):
        return self.db.query("SELECT o.*,COALESCE(m.name,'Guest') AS member_name FROM orders o LEFT JOIN members m ON m.id=o.member_id ORDER BY o.id DESC LIMIT ?",(limit,))

    def order(self, code_or_id):
        if isinstance(code_or_id,int):
            record=self.db.one("SELECT * FROM orders WHERE id=?",(code_or_id,))
        else:
            record=self.db.one("SELECT * FROM orders WHERE code=?",(str(code_or_id).strip().upper(),))
        if not record: return None
        record['items']=self.db.query("SELECT i.*,s.name AS stall_name FROM order_items i JOIN stalls s ON s.id=i.stall_id WHERE i.order_id=? ORDER BY s.id,i.id",(record['id'],))
        return record

    def confirm_demo_payment(self, code):
        with self.db.connect(write=True) as db:
            o=db.execute("SELECT * FROM orders WHERE code=?",(str(code).strip().upper(),)).fetchone()
            if not o: raise ValidationError("Order not found.")
            if o['status']!='AWAITING_PAYMENT': raise ValidationError("This order is not awaiting payment.")
            tag='CASH_CONFIRMED_DEMO' if o['payment_method']=='Cash' else 'DIGITAL_SIMULATED'
            points=0
            if o['member_id']:
                # Points and lifetime spending are credited once when payment is confirmed.
                member_row=db.execute('SELECT * FROM members WHERE id=?',(o['member_id'],)).fetchone()
                member=Member(member_row['id'],member_row['name'],member_row['points'])
                points=member.points_for_paid_order(o['total_cents'])
                member.points+=points
                db.execute('UPDATE members SET points=?,total_spent_cents=total_spent_cents+? WHERE id=?',
                           (member.points,o['total_cents'],o['member_id']))
                db.execute('INSERT INTO points_events(member_id,order_id,delta,note,created_at) VALUES (?,?,?,?,?)',
                           (o['member_id'],o['id'],points,'Confirmed demo payment',timestamp()))
            db.execute("UPDATE orders SET payment_status=?,status='PREPARING',points_earned=? WHERE id=?",(tag,points,o['id']))
            db.execute("UPDATE order_items SET kitchen_status='PREPARING' WHERE order_id=?",(o['id'],))
            db.execute("INSERT INTO payment_events(order_id,event_name,description,created_at) VALUES (?,?,?,?)",(o['id'],tag,o['payment_method'],timestamp()))
            return points

    def stall_ready(self, code, stall_id):
        with self.db.connect(write=True) as db:
            o=db.execute("SELECT * FROM orders WHERE code=?",(str(code).strip().upper(),)).fetchone()
            if not o: raise ValidationError("Order not found.")
            if o['status'] not in ('PREPARING','READY'):
                raise ValidationError("Cashier must confirm payment before marking ready.")
            matched=db.execute("SELECT 1 FROM order_items WHERE order_id=? AND stall_id=?",(o['id'],int(stall_id))).fetchone()
            if not matched: raise ValidationError("This stall has no items in the selected order.")
            db.execute("UPDATE order_items SET kitchen_status='READY' WHERE order_id=? AND stall_id=?",(o['id'],int(stall_id)))
            count=db.execute("SELECT COUNT(*) AS n FROM order_items WHERE order_id=? AND kitchen_status!='READY'",(o['id'],)).fetchone()['n']
            db.execute("UPDATE orders SET status=? WHERE id=?",('READY' if count==0 else 'PREPARING',o['id']))

    def fulfill_order(self, code):
        """Finish self-collection or table delivery and award points exactly once."""
        with self.db.connect(write=True) as db:
            o=db.execute("SELECT * FROM orders WHERE code=?",(str(code).strip().upper(),)).fetchone()
            if not o: raise ValidationError("Order not found.")
            if o['status']!='READY': raise ValidationError("All stall tickets must be READY first.")
            db.execute("UPDATE orders SET status='COMPLETED' WHERE id=?",(o['id'],))
            return o['points_earned']  # already credited at payment; never credit twice

    def cancel_unpaid_order(self, code):
        with self.db.connect(write=True) as db:
            o=db.execute("SELECT * FROM orders WHERE code=?",(str(code).strip().upper(),)).fetchone()
            if not o or o['status']!='AWAITING_PAYMENT':
                raise ValidationError("Only an unpaid order can be cancelled.")
            rows=db.execute("SELECT menu_item_id,quantity FROM order_items WHERE order_id=?",(o['id'],)).fetchall()
            for r in rows:
                db.execute("UPDATE menu_items SET stock=stock+? WHERE id=?",(r['quantity'],r['menu_item_id']))
            if o['voucher_code']:
                db.execute("UPDATE vouchers SET used_order_id=NULL WHERE code=? AND used_order_id=?",(o['voucher_code'],o['id']))
            db.execute("UPDATE orders SET status='CANCELLED' WHERE id=?",(o['id'],))
            db.execute("INSERT INTO payment_events(order_id,event_name,description,created_at) VALUES (?,?,?,?)",
                       (o['id'],'CANCELLED','Unpaid order voided and stock returned',timestamp()))

    def summary(self):
        orders=self.db.one("SELECT COUNT(*) AS all_count,COALESCE(SUM(CASE WHEN status='COMPLETED' THEN total_cents ELSE 0 END),0) AS sales, SUM(CASE WHEN status='AWAITING_PAYMENT' THEN 1 ELSE 0 END) AS pending FROM orders")
        members=self.db.one("SELECT COUNT(*) AS n FROM members")
        return {'orders':orders['all_count'],'completed_sales_cents':orders['sales'],'pending':orders['pending'],'members':members['n'],
                'stalls':len(self.stalls()),'items':len(self.items())}

    def sales_by_stall(self):
        return self.db.query("""SELECT s.id,s.name,s.category,COALESCE(SUM(CASE WHEN o.status='COMPLETED' THEN i.quantity*i.unit_price_cents ELSE 0 END),0) AS gross_cents,
              COALESCE(SUM(CASE WHEN o.status='COMPLETED' THEN i.quantity ELSE 0 END),0) AS units
              FROM stalls s LEFT JOIN order_items i ON i.stall_id=s.id
              LEFT JOIN orders o ON o.id=i.order_id
              GROUP BY s.id ORDER BY gross_cents DESC,s.id""")

    def export_orders_csv(self, destination):
        rows=self.orders(limit=100000)
        fields=['code','created_at','member_id','fulfillment','table_number','payment_method','payment_status','status','subtotal_cents','delivery_fee_cents','discount_cents','total_cents','points_earned']
        with open(destination,'w',newline='',encoding='utf-8-sig') as f:
            out=csv.DictWriter(f,fieldnames=fields);out.writeheader()
            for row in rows: out.writerow({k: row.get(k) for k in fields})
        return len(rows)

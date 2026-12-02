"""Functional and OOP checks using an isolated temporary database."""
import json
import tempfile
import unittest
from pathlib import Path
from urllib.request import Request, urlopen

from hub.mobile import MobileServer
from hub.models import (AvailabilityError, Basket, CashPayment, Currency,
                        DuitNowPayment, EWalletPayment, Fulfillment, HubError,
                        LoyaltyError, Member, MenuItem, PAYMENT_DIRECTORY,
                        PaymentMethod, ValidationError)
from hub.receipt import export_member_card, export_receipt_pdf
from hub.service import HawkerService


class HubTests(unittest.TestCase):
    """Verifies ordering, payment mock, cards, vouchers and local mobile API."""

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.service = HawkerService(self.root / 'test.sqlite3')

    def finish(self, order_code):
        order = self.service.order(order_code)
        self.service.confirm_demo_payment(order_code)
        for stall in {item['stall_id'] for item in order['items']}:
            self.service.stall_ready(order_code, stall)
        return self.service.fulfill_order(order_code)

    def test_seed_and_menu(self):
        self.assertEqual(len(self.service.stalls()), 25)
        self.assertEqual(len(self.service.items()), 300)
        self.assertEqual(len(self.service.stalls('Halal')), 12)
        self.assertEqual(len(self.service.stalls('Vegetarian')), 8)
        self.assertEqual(len(self.service.stalls('Non-halal')), 5)
        for stall in self.service.stalls():
            self.assertEqual(len(self.service.items(stall_id=stall['id'])), 12)

    def test_polymorphism_and_properties(self):
        self.assertTrue(issubclass(DuitNowPayment, PaymentMethod))
        self.assertTrue(issubclass(EWalletPayment, PaymentMethod))
        labels = [payment.label() for payment in PAYMENT_DIRECTORY.payments.values()]
        self.assertEqual(len(labels), 6)
        self.assertEqual(len(set(labels)), 6)
        self.assertNotEqual(DuitNowPayment().instructions(), CashPayment().instructions())
        item = MenuItem(1, 1, 'Laksa', 550, 3)
        self.assertEqual(item.line_total(2), 1100)
        with self.assertRaises(ValidationError):
            item.price_cents = -3
        with self.assertRaises(ValidationError):
            item.stock = -2
        with self.assertRaises(ValidationError):
            item.name = ''
        with self.assertRaises(LoyaltyError):
            Member('SC000001', 'User', -1)
        with self.assertRaises(ValidationError):
            Fulfillment('Table delivery', 99)
        self.assertEqual(Currency.format(225), 'RM 2.25')
        b = Basket()
        b.add(item, 1)
        self.assertEqual(b.subtotal(), 550)

    def test_multi_stall_order_and_member_points(self):
        member = self.service.register_member('Demo Student')
        code = self.service.place_order(
            [{'item_id': 1, 'qty': 2}, {'item_id': 154, 'qty': 1},
             {'item_id': 266, 'qty': 1}],
            'Table delivery', '15', 'Cash', member,
        )
        order = self.service.order(code)
        self.assertEqual(len({i['stall_id'] for i in order['items']}), 3)
        self.assertEqual(order['delivery_fee_cents'], 200)
        self.assertEqual(order['status'], 'AWAITING_PAYMENT')
        self.assertEqual(self.service.member(member)['points'], 0)
        order_amount=order['total_cents']
        earned = self.finish(code)
        self.assertEqual(earned,(order_amount//1000)*10)
        self.assertEqual(self.service.member(member)['total_spent_cents'],order_amount)
        self.assertEqual(self.service.order(code)['status'], 'COMPLETED')
        self.assertEqual(self.service.member(member)['points'], earned)
        with self.assertRaises(ValidationError):
            self.service.fulfill_order(code)
        self.assertEqual(self.service.member(member)['points'], earned)

    def test_voucher_redemption_and_unpaid_cancellation(self):
        member = self.service.register_member('Voucher Demo')
        code = self.service.place_order([{'item_id': 40, 'qty': 12}],
                                        'Self-collection', '', 'E-wallet (demo)', member)
        self.finish(code)
        self.assertGreaterEqual(self.service.member(member)['points'], 100)
        voucher = self.service.redeem_points(member, 100)
        self.assertEqual(self.service.vouchers(member)[0]['code'], voucher)
        code2 = self.service.place_order([{'item_id': 1, 'qty': 1}],
                                         'Self-collection', '', 'Cash', member, voucher)
        order = self.service.order(code2)
        self.assertEqual(order['discount_cents'], min(1000, order['subtotal_cents']))
        with self.assertRaises(LoyaltyError):
            self.service.place_order([{'item_id': 2, 'qty': 1}],
                                     'Self-collection', '', 'Cash', member, voucher)
        self.service.cancel_unpaid_order(code2)
        self.assertIsNone(self.service.vouchers(member)[0]['used_order_id'])
        self.assertEqual(self.service.order(code2)['status'], 'CANCELLED')

    def test_bad_inputs_and_stock(self):
        with self.assertRaises(ValidationError):
            self.service.place_order([], 'Self-collection', None, 'Cash')
        with self.assertRaises(ValidationError):
            self.service.place_order([{'item_id': 1, 'qty': 1}],
                                     'Table delivery', None, 'Cash')
        with self.assertRaises(ValidationError):
            self.service.place_order([{'item_id': 1, 'qty': 999}],
                                     'Self-collection', None, 'Cash')
        with self.assertRaises(ValidationError):
            self.service.update_item(1, -500, 10, True)
        with self.assertRaises(ValidationError):
            self.service.update_item(1, 550, 0, False)
        key=self.service.authenticate_stall(1,'1234')
        self.service.update_item(1, 550, 0, False, key)
        with self.assertRaises(AvailabilityError):
            self.service.place_order([{'item_id': 1, 'qty': 1}],
                                     'Self-collection', None, 'Cash')

    def test_stall_pin_management_and_menu_add(self):
        with self.assertRaises(ValidationError):
            self.service.authenticate_stall(1, '0000')
        stall=self.service.authenticate_stall(1, '1234')
        with self.assertRaises(ValidationError):
            self.service.add_menu_item(2,'New Drink','Cool drink','Drink',550,20,stall)
        item_id=self.service.add_menu_item(1,'Iced Roselle','Fresh roselle','Drink',550,20,stall)
        self.assertEqual(self.service.items(stall_id=1)[-1]['id'],item_id)
        self.service.update_item(item_id,650,25,True,stall,'Iced Roselle Tea','Local roselle','Drink')
        self.assertEqual(self.service.db.one('SELECT price_cents FROM menu_items WHERE id=?',(item_id,))['price_cents'],650)
        self.service.change_staff_pin(1,'5678',stall)
        with self.assertRaises(ValidationError):self.service.authenticate_stall(1,'1234')
        self.assertTrue(self.service.authenticate_stall(1,'5678'))
        manager=self.service.authenticate_management('1234')
        self.service.update_item(13,550,20,True,manager)
        self.service.lock_staff(stall)
        with self.assertRaises(ValidationError):self.service.add_menu_item(1,'Second','New','Food',550,10,stall)

    def test_earn_after_payment_once_and_free_drink(self):
        member=self.service.register_member('Rewards Member')
        code=self.service.place_order([{'item_id':40,'qty':12}], 'Self-collection',None,'Cash',member)
        payable=self.service.order(code)['total_cents']
        self.assertEqual(self.service.member(member)['points'],0)
        self.service.confirm_demo_payment(code)
        points=(payable//1000)*10
        self.assertEqual(self.service.member(member)['points'],points)
        self.assertEqual(self.service.member(member)['total_spent_cents'],payable)
        with self.assertRaises(ValidationError):self.service.confirm_demo_payment(code)
        self.assertEqual(self.service.member(member)['points'],points)
        for sid in {i['stall_id'] for i in self.service.order(code)['items']}:
            self.service.stall_ready(code,sid)
        self.service.fulfill_order(code)
        self.assertEqual(self.service.member(member)['points'],points)
        code100=self.service.redeem_points(member,100)
        v=self.service.db.one('SELECT * FROM vouchers WHERE code=?',(code100,))
        self.assertEqual((v['amount_cents'],v['free_drink']),(1000,1))
        code2=self.service.place_order([{'item_id':1,'qty':2},{'item_id':121,'qty':1}],
                        'Self-collection',None,'Cash',member,code100)
        rec=self.service.order(code2)
        self.assertGreater(rec['free_drink_discount_cents'],0)
        self.assertEqual(rec['discount_cents'],1000+rec['free_drink_discount_cents'])
        self.service.cancel_unpaid_order(code2)
        self.assertIsNone(self.service.db.one('SELECT used_order_id FROM vouchers WHERE code=?',(code100,))['used_order_id'])
        for cost,val in ((200,2000),(500,5000),(1000,10000)):
            self.assertEqual(__import__('hub.service',fromlist=['VOUCHER_TIERS']).VOUCHER_TIERS[cost],val)

    def test_receipt_member_card_and_csv(self):
        member = self.service.register_member('Sample Member')
        code = self.service.place_order([{'item_id': 1, 'qty': 2}],
                                        'Self-collection', None, 'Cash', member)
        self.finish(code)
        pdf = self.root / 'example_receipt.pdf'
        card = self.root / 'example_member.png'
        csv_path = self.root / 'orders.csv'
        self.assertEqual(export_receipt_pdf(self.service.order(code), pdf), str(pdf))
        self.assertGreater(pdf.stat().st_size, 500)
        self.assertEqual(export_member_card(self.service.member(member), card), str(card))
        self.assertGreater(card.stat().st_size, 1000)
        self.assertEqual(self.service.export_orders_csv(csv_path), 1)
        self.assertIn(code, csv_path.read_text(encoding='utf-8-sig'))

    def test_mobile_api(self):
        server = MobileServer(self.service)
        port = server.start('127.0.0.1', 0)
        self.addCleanup(server.stop)
        base = f'http://127.0.0.1:{port}'
        with urlopen(base + '/api/stalls') as result:
            self.assertEqual(len(json.load(result)['stalls']), 25)
        with urlopen(base + '/api/menu?stall=1') as result:
            self.assertEqual(len(json.load(result)['items']), 12)
        body = json.dumps({'items': [{'item_id': 1, 'qty': 1}],
                           'fulfillment': 'Table delivery', 'table_number': 9,
                           'payment_method': 'DuitNow QR (demo)'}).encode('utf-8')
        request = Request(base + '/api/order', body,
                          headers={'Content-Type': 'application/json'}, method='POST')
        with urlopen(request) as response:
            order = json.load(response)
        self.assertTrue(order['code'].startswith('SH-'))
        with urlopen(base + '/api/order-status?code=' + order['code']) as result:
            self.assertEqual(json.load(result)['table_number'], 9)


if __name__ == '__main__':
    unittest.main()

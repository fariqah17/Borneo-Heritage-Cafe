instructions = self.service.process_payment(
            order, 'Cash', order.calculate_total()
        )
        self.assertIn('cash', instructions.lower())
        self.assertEqual(order._status, 'Paid')

        with self.assertRaises(Exception):
            self.service.process_payment(order, 'Cash', order.calculate_total())

    def test_fulfillment_and_currency(self):
        dine_in = Fulfillment('Dine-in', 9)
        takeaway = Fulfillment('Takeaway')
        self.assertEqual(dine_in.table_number, 9)
        self.assertEqual(dine_in.delivery_fee(), 200)
        self.assertIsNone(takeaway.table_number)
        self.assertEqual(takeaway.delivery_fee(), 0)
        with self.assertRaises(ValueError):
            Fulfillment('Dine-in', None)

    def test_unpaid_cancellation_and_stock(self):
        customer, order = self.create_order(2, 2)
        item = order._lines[0].menu_item
        self.assertEqual(item.stock, 13)
        self.service.cancel_unpaid_order(order)
        self.assertEqual(order._status, 'Cancelled')
        self.assertEqual(item.stock, 15)

    def test_bad_inputs_and_stock(self):
        customer = Customer.create_customer('Demo Customer', '0123456789')
        order = customer.place_order()
        with self.assertRaises(Exception):
            self.service.place_order(customer, order)

        item = self.service.get_available_menu()[0]
        with self.assertRaises(Exception):
            order.add_item(item, 999)

        customer2 = Customer.create_customer('Another Customer', '0199999999')
        order2 = customer2.place_order()
        order2.add_item(item, 1)
        self.service.place_order(customer2, order2)
        with self.assertRaises(Exception):
            self.service.process_payment(order2, 'Unknown Payment', 1500)

    def test_receipt_pdf(self):
        customer, order = self.create_order(1, 2)
        self.service.process_payment(order, 'Cash', order.calculate_total())
        pdf = self.root / 'example_receipt.pdf'
        self.assertEqual(
            export_receipt_pdf(order, pdf, payment_method='Cash'),
            str(pdf)
        )
        self.assertGreater(pdf.stat().st_size, 500)

    def test_mobile_api(self):
        server = MobileServer(self.service)
        port = server.start('127.0.0.1', 0)
        self.addCleanup(server.stop)
        base = f'http://127.0.0.1:{port}'

        with urlopen(base + '/api/menu') as result:
            self.assertEqual(len(json.load(result)['items']), 3)

        with urlopen(base + '/api/payments') as result:
            methods = json.load(result)['methods']
            self.assertIn('Cash', methods)

        body = json.dumps({
            'name': 'Mobile Customer',
            'phone': '0123456789',
            'items': [{'item_id': 1, 'quantity': 1}],
            'fulfillment': 'Self-collection',
            'payment_method': 'Cash'
        }).encode('utf-8')
        request = Request(
            base + '/api/order', body,
            headers={'Content-Type': 'application/json'}, method='POST'
        )
        with urlopen(request) as response:
            order = json.load(response)

        self.assertIn('order_id', order)
        self.assertEqual(order['status'], 'Paid')
        self.assertEqual(order['total_cents'], 1500)

        with urlopen(
            base + '/api/order-status?order_id=' + str(order['order_id'])
        ) as result:
            status = json.load(result)
        self.assertEqual(status['status'], 'Paid')


if __name__ == '__main__':
    unittest.main()